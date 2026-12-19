"""Pipeline RAG: pregunta -> recuperación -> abstención -> LLM -> verificación -> respuesta."""

import logging
import time
from dataclasses import dataclass, field

from app.config import settings
from app.embeddings.base import Embedder, EmbeddingError
from app.llm.base import LLM, LLMError
from app.llm.cloudflare import neuronas_estimadas
from app.rag.contexto import construir_contexto
from app.rag.enriquecimiento import OpcionesEnriquecimiento, complementar
from app.rag.esquema import ESQUEMA_SALIDA, SalidaInvalida, SalidaModelo, parsear_salida
from app.rag.multiconsulta import combinar
from app.rag.prompt import SYSTEM_PROMPT, mensaje_usuario, nota_reintento_cita
from app.rag.recuperacion import Buscador, Fragmento, Recuperacion
from app.rag.reescritura import Reescritor, Reformulacion
from app.rag.verificacion import Descarte, Verificacion, verificar_citas
from app.schemas import (
    MENSAJE_SIN_INFORMACION,
    MetaOut,
    RespuestaOut,
)

log = logging.getLogger(__name__)

# 1 petición + 1 reintento, compartido: si la salida no es JSON válido, o si es válida pero la
# verificación descarta TODAS sus afirmaciones por la cita literal. Nunca más de 2 llamadas.
INTENTOS_LLM = 2


@dataclass
class ConfigRag:
    umbral_similitud: float = 0.45
    k_articulos: int = 5
    k_considerandos: int = 2
    presupuesto_contexto_caracteres: int = 10000
    enriquecimiento: OpcionesEnriquecimiento = field(default_factory=OpcionesEnriquecimiento)
    # Con reescritura: puestos de `k_articulos` reservados a la búsqueda original (0 = ninguno).
    reescritura_reserva_original: int = 0

    @classmethod
    def desde_settings(cls) -> "ConfigRag":
        return cls(
            settings.umbral_similitud,
            settings.k_articulos,
            settings.k_considerandos,
            settings.presupuesto_contexto_caracteres,
            OpcionesEnriquecimiento(
                glosario=settings.busqueda_glosario,
                remisiones_adelante=settings.busqueda_remisiones_adelante,
                remisiones_atras=settings.busqueda_remisiones_atras,
                glosario_max=settings.glosario_max,
                remisiones_max=settings.remisiones_max,
                glosario_reformulaciones_max=settings.glosario_reformulaciones_max,
            ),
            settings.reescritura_reserva_original,
        )


@dataclass
class Consumo:
    llamadas_llm: int = 0
    tokens_entrada: int | None = None
    tokens_salida: int | None = None
    neuronas: float | None = None


@dataclass
class ResultadoPipeline:
    respuesta: RespuestaOut
    consumo: Consumo
    afirmaciones_descartadas: int = 0
    ids_descartados: int = 0
    ids_corregidos: int = 0
    # Para las evaluaciones (nunca en la API): afirmaciones descartadas con su motivo, de la
    # salida que se usó (la del reintento, si lo hubo); si hubo reintento por cita, y la causa
    # de la abstención en la barrera 2: "modelo" | "cita" | "verificacion".
    descartes: list[Descarte] = field(default_factory=list)
    reintento_por_cita: bool = False
    causa_barrera2: str | None = None
    # Solo con reescritura activa y si la barrera 1 dejó pasar la pregunta (uso interno: logs
    # y scripts; las reformulaciones nunca se devuelven en la API).
    reescritura: Reformulacion | None = None
    # Para las evaluaciones (nunca se devuelven en la API): los fragmentos que realmente se
    # enviaron al modelo (con su `origen`) y la barrera que abstuvo (1, 2) o None si respondió.
    contexto: list[Fragmento] = field(default_factory=list)
    barrera: int | None = None


def _causa_barrera2(salida: SalidaModelo, verificacion: Verificacion) -> str:
    if salida.sin_informacion:
        return "modelo"
    return "cita" if verificacion.vaciada_por_cita else "verificacion"


class Pipeline:
    def __init__(
        self,
        embedder: Embedder,
        buscador: Buscador,
        llm: LLM,
        config: ConfigRag | None = None,
        reescritor: Reescritor | None = None,
    ) -> None:
        self._embedder = embedder
        self._buscador = buscador
        self._llm = llm
        self._config = config or ConfigRag.desde_settings()
        self._reescritor = reescritor  # None = reescritura apagada

    def responder(self, pregunta: str) -> ResultadoPipeline:
        inicio = time.perf_counter()
        cfg = self._config

        vector = self._embedder.embed_query(pregunta)
        # Una sola conexión a la BD para todas las búsquedas de esta pregunta.
        with self._buscador.sesion() as buscador:
            original = buscador.buscar(vector, cfg.k_articulos, cfg.k_considerandos)
            # La barrera 1 usa SOLO la similitud de la pregunta original.
            similitud_max = original.similitud_max

            # Barrera 1: sin artículo/anexo suficientemente parecido no se llama al LLM (ni se
            # reescribe: las preguntas que se abstienen no cambian y no gastan neuronas).
            if not original.citables or similitud_max < cfg.umbral_similitud:
                log.info(
                    "abstención sin LLM: similitud_max=%.3f < umbral=%.2f",
                    similitud_max,
                    cfg.umbral_similitud,
                )
                return self._abstencion(inicio, similitud_max, Consumo(), barrera=1)

            recuperados, reescritura = original, None
            if self._reescritor is not None:
                reescritura = self._reescritor.reformular(pregunta)
                recuperados = self._buscar_con_reformulaciones(buscador, original, reescritura)

        # Glosario y remisiones (si están activados): citables extra tras los recuperados.
        # El glosario mira la pregunta original y, con prioridad menor, las reformulaciones.
        anadidos = complementar(
            recuperados.citables,
            pregunta,
            cfg.enriquecimiento,
            reformulaciones=reescritura.textos if reescritura else (),
        )
        contexto = construir_contexto(
            recuperados.citables + anadidos,
            recuperados.considerandos,
            cfg.presupuesto_contexto_caracteres,
        )
        if contexto.omitidos:
            log.info("contexto: %d fragmentos no cupieron en el presupuesto", contexto.omitidos)

        usuario = mensaje_usuario(contexto.texto, pregunta)
        consumo = Consumo()
        salida = self._generar(usuario, consumo)
        # Solo se aceptan ids de los fragmentos que realmente se enviaron al modelo.
        verificacion = verificar_citas(salida, contexto.fragmentos)
        reintento_por_cita = False
        if verificacion.vaciada_por_cita and consumo.llamadas_llm < INTENTOS_LLM:
            reintento_por_cita = True
            log.info("todas las citas literales fallaron: se reintenta una vez con aviso")
            otra = self._generar(
                f"{usuario}\n\n{nota_reintento_cita(verificacion.descartes)}",
                consumo,
                abstener=True,
            )
            if otra is not None:
                salida, verificacion = otra, verificar_citas(otra, contexto.fragmentos)

        if verificacion.vacia:
            resultado = self._abstencion(inicio, similitud_max, consumo, barrera=2)
            resultado.causa_barrera2 = _causa_barrera2(salida, verificacion)
        else:
            respuesta = RespuestaOut(
                estado="respondida",
                afirmaciones=verificacion.afirmaciones,
                citas=verificacion.citas,
                meta=self._meta(inicio, similitud_max),
            )
            resultado = ResultadoPipeline(respuesta, consumo)
        resultado.afirmaciones_descartadas = verificacion.afirmaciones_descartadas
        resultado.ids_descartados = verificacion.ids_descartados
        resultado.ids_corregidos = verificacion.ids_corregidos
        resultado.descartes = list(verificacion.descartes)
        resultado.reintento_por_cita = reintento_por_cita
        resultado.reescritura = reescritura
        resultado.contexto = list(contexto.fragmentos)
        return resultado

    def _buscar_con_reformulaciones(
        self, buscador: Buscador, original: Recuperacion, reescritura: Reformulacion
    ) -> Recuperacion:
        """Busca con cada reformulación (misma conexión) y combina con la original.

        Cualquier fallo al embeber o buscar una reformulación se degrada a la búsqueda original:
        la reescritura es una mejora opcional, nunca un motivo de error.
        """
        cfg = self._config
        if not reescritura.textos:
            return original
        try:
            extras = [
                buscador.buscar(
                    self._embedder.embed_query(texto), cfg.k_articulos, cfg.k_considerandos
                )
                for texto in reescritura.textos
            ]
        except EmbeddingError as e:
            reescritura.error = f"embedding de reformulación: {type(e).__name__}"
            reescritura.textos = []
            log.warning("reescritura descartada (se sigue con la original): %s", reescritura.error)
            return original
        return combinar(
            [original, *extras],
            cfg.k_articulos,
            cfg.k_considerandos,
            cfg.reescritura_reserva_original,
        )

    def _generar(
        self, usuario: str, consumo: Consumo, abstener: bool = False
    ) -> SalidaModelo | None:
        """Llama al LLM hasta obtener una salida válida, sin pasar de `INTENTOS_LLM` llamadas en
        total (cuenta las de `consumo`). Si se agotan: `LLMError`, o None con `abstener` (el
        reintento por cita, que ya tiene una salida válida previa a la que volver)."""
        while consumo.llamadas_llm < INTENTOS_LLM:
            r = self._llm.generar(SYSTEM_PROMPT, usuario, ESQUEMA_SALIDA)  # LLMError sube tal cual
            consumo.llamadas_llm += 1
            if r.tokens_entrada is not None:
                consumo.tokens_entrada = (consumo.tokens_entrada or 0) + r.tokens_entrada
            if r.tokens_salida is not None:
                consumo.tokens_salida = (consumo.tokens_salida or 0) + r.tokens_salida
            consumo.neuronas = neuronas_estimadas(
                self._llm.model, consumo.tokens_entrada, consumo.tokens_salida
            )
            try:
                return parsear_salida(r.texto)
            except SalidaInvalida as e:
                # Se registra solo el motivo y la longitud: nunca el contenido de la salida.
                log.warning(
                    "salida inválida del modelo (intento %d): %s (len=%d)",
                    consumo.llamadas_llm,
                    e,
                    len(r.texto),
                )
        if abstener:
            return None
        raise LLMError(f"El modelo no devolvió una salida válida tras {INTENTOS_LLM} intentos")

    def _meta(self, inicio: float, similitud_max: float) -> MetaOut:
        return MetaOut(
            modelo=self._llm.model,
            latencia_ms=round((time.perf_counter() - inicio) * 1000),
            similitud_max=round(similitud_max, 4),
        )

    def _abstencion(
        self, inicio: float, similitud_max: float, consumo: Consumo, barrera: int
    ) -> ResultadoPipeline:
        respuesta = RespuestaOut(
            estado="sin_informacion",
            afirmaciones=[],
            citas=[],
            mensaje=MENSAJE_SIN_INFORMACION,
            meta=self._meta(inicio, similitud_max),
        )
        return ResultadoPipeline(respuesta, consumo, barrera=barrera)
