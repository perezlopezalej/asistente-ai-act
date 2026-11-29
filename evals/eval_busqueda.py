"""Evalúa SOLO la búsqueda (sin LLM) y calibra UMBRAL_SIMILITUD con `evals/golden.jsonl`.

Usa el mismo código del pipeline (embedder + BuscadorPostgres + `complementar` +
`construir_contexto`). Requiere .env (Cloudflare y Neon). Los embeddings de las preguntas se
cachean en `evals/cache/` (modelo + texto).

Variantes (fase 4c), combinables con «+»: A = small-to-big, B = glosario, C1 = remisiones hacia
delante, C2 = remisiones hacia atrás, C = C1+C2, k8 (o D) = k_articulos 8. `base` = nada.
Fase 4c-E (reescritura de consultas): E = se busca también con las reformulaciones del LLM y se
combinan por similitud máxima; E-reserva = igual, pero los 3 primeros puestos son siempre de la
búsqueda original. Las reformulaciones se cachean en `evals/cache/reformulaciones.json` (modelo +
prompt + pregunta) y se guardan por pregunta en `busqueda_<variante>.json`. La barrera 1 (curva
del umbral) usa SOLO la similitud de la pregunta original. E NO entra en `--todas` (cuesta
neuronas): se pide con `--variante A+B+C+E`.
Métrica principal: esenciales en el CONTEXTO FINAL (lo que recibiría el LLM).

Uso (desde `backend/`):
    uv run python ../evals/eval_busqueda.py                        # = --variante base
    uv run python ../evals/eval_busqueda.py --variante A+B+C
    uv run python ../evals/eval_busqueda.py --variante A+B+C+E --variante A+B+C+E-reserva
    uv run python ../evals/eval_busqueda.py --todas
    uv run python ../evals/eval_busqueda.py --comparativa          # solo regenera comparativa.md
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.config import settings  # noqa: E402
from app.rag.contexto import construir_contexto  # noqa: E402
from app.rag.enriquecimiento import (  # noqa: E402
    OpcionesEnriquecimiento,
    complementar,
    glosario_detectado,
)
from app.rag.multiconsulta import combinar  # noqa: E402
from app.rag.reescritura import Reformulacion  # noqa: E402

GOLDEN = RAIZ / "evals" / "golden.jsonl"
CACHE = RAIZ / "evals" / "cache" / "embeddings.json"
CACHE_REFORMULACIONES = RAIZ / "evals" / "cache" / "reformulaciones.json"
SALIDA = RAIZ / "evals" / "resultados"

K_BASE = 5
K_AMPLIO = 20
RESERVA_E = 3  # E-reserva: los 3 primeros puestos de los 5 son de la búsqueda original
UMBRALES = [round(0.40 + i * 0.01, 2) for i in range(31)]  # 0,40 … 0,70
MAX_RECHAZOS_INJUSTOS = 1
TIPOS_CON_IDS = ("directa", "coloquial", "caso_concreto")
K_D = 8  # experimento D: k_articulos = 8
ORIGENES = ("busqueda", "glosario", "remision")
VARIANTES_TODAS = ["base", "A", "B", "C1", "C2", "C", "k8", "A+B+C", "A+B+C+k8"]


# --- métricas (puras) ---


def posiciones(ids: list[str], ranking: list[str]) -> dict[str, int | None]:
    """Posición (1-based) de cada id en el ranking, o None si no aparece."""
    return {i: (ranking.index(i) + 1 if i in ranking else None) for i in ids}


def hit_en_k(relevantes: list[str], ranking: list[str], k: int) -> bool:
    return any(i in ranking[:k] for i in relevantes)


def recall_en_k(relevantes: list[str], ranking: list[str], k: int) -> float:
    if not relevantes:
        return 0.0
    return sum(1 for i in relevantes if i in ranking[:k]) / len(relevantes)


def todos_esenciales_en_k(esenciales: list[str], ranking: list[str], k: int) -> bool:
    return all(i in ranking[:k] for i in esenciales)


def rr_primer_esencial(esenciales: list[str], ranking: list[str]) -> float:
    """1/posición del primer esencial que aparece en el ranking; 0 si ninguno aparece."""
    pos = [p for p in posiciones(esenciales, ranking).values() if p is not None]
    return 1 / min(pos) if pos else 0.0


def _media(valores: list[float]) -> float | None:
    return sum(valores) / len(valores) if valores else None


def metricas(filas: list[dict]) -> dict:
    """Cada fila: ids_relevantes, ids_esenciales, ranking5 (k=5) y ranking20 (k=20)."""
    return {
        "n": len(filas),
        "hit@5": _media([float(hit_en_k(f["ids_relevantes"], f["ranking5"], 5)) for f in filas]),
        "recall@5": _media([recall_en_k(f["ids_relevantes"], f["ranking5"], 5) for f in filas]),
        "esenciales@5": _media(
            [float(todos_esenciales_en_k(f["ids_esenciales"], f["ranking5"], 5)) for f in filas]
        ),
        "mrr": _media([rr_primer_esencial(f["ids_esenciales"], f["ranking20"]) for f in filas]),
    }


def metricas_por_tipo(filas: list[dict]) -> dict[str, dict]:
    res = {"global": metricas(filas)}
    for tipo in TIPOS_CON_IDS:
        sub = [f for f in filas if f["tipo"] == tipo]
        if sub:
            res[tipo] = metricas(sub)
    return res


def curva_umbral(
    sims_con_respuesta: list[float], sims_abstencion: list[float], umbrales: list[float] = UMBRALES
) -> list[dict]:
    """Por umbral: rechazos injustos (con respuesta y sim < umbral) y aceptaciones
    (debe abstenerse y sim >= umbral). Misma condición que el pipeline (rechaza si < umbral)."""
    return [
        {
            "umbral": u,
            "rechazos_injustos": sum(1 for s in sims_con_respuesta if round(s, 6) < u),
            "aceptaciones": sum(1 for s in sims_abstencion if round(s, 6) >= u),
        }
        for u in umbrales
    ]


def recomendar_umbral(curva: list[dict], max_rechazos: int = MAX_RECHAZOS_INJUSTOS) -> float | None:
    """Entre los umbrales con el mínimo de rechazos injustos, el más alto.

    Solo se admite más de 0 rechazos si ningún umbral tiene 0, y nunca más de `max_rechazos`
    (None si el mínimo lo supera).
    """
    if not curva:
        return None
    minimo = min(c["rechazos_injustos"] for c in curva)
    if minimo > max_rechazos:
        return None
    return max(c["umbral"] for c in curva if c["rechazos_injustos"] == minimo)


# --- caché de embeddings ---


def clave_cache(modelo: str, texto: str) -> str:
    return hashlib.sha256(f"{modelo}\n{texto}".encode()).hexdigest()


def vectores_con_cache(
    textos: list[str], modelo: str, embedder, ruta: Path = CACHE
) -> list[list[float]]:
    cache: dict[str, list[float]] = {}
    if ruta.exists():
        cache = json.loads(ruta.read_text(encoding="utf-8"))
    nuevo = False
    for t in textos:
        k = clave_cache(modelo, t)
        if k not in cache:
            cache[k] = embedder.embed_query(t)
            nuevo = True
    if nuevo:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(cache), encoding="utf-8")
    return [cache[clave_cache(modelo, t)] for t in textos]


# --- caché de reformulaciones (reescritura de consultas) ---


def clave_reformulacion(modelo: str, huella: str, pregunta: str) -> str:
    """Clave de la caché: modelo + huella del prompt/esquema/opciones + pregunta."""
    return hashlib.sha256(f"{modelo}\n{huella}\n{pregunta}".encode()).hexdigest()


def reformulaciones_con_cache(
    preguntas: list[str], reescritor, ruta: Path = CACHE_REFORMULACIONES
) -> list[Reformulacion]:
    """Reformulaciones de cada pregunta, llamando al LLM solo si no están en la caché.

    Se cachean (con sus tokens, neuronas y latencia) solo las llamadas sin error: un fallo
    puntual no debe quedar congelado. Se guarda tras cada llamada nueva, por si se interrumpe.
    """
    cache: dict[str, dict] = {}
    if ruta.exists():
        cache = json.loads(ruta.read_text(encoding="utf-8"))
    huella = reescritor.huella()
    resultado = []
    for p in preguntas:
        k = clave_reformulacion(reescritor.model, huella, p)
        if k in cache:
            resultado.append(Reformulacion.desde_dict(cache[k]))
            continue
        r = reescritor.reformular(p)
        if r.error is None:
            cache[k] = r.a_dict()
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        resultado.append(r)
    return resultado


# --- variantes ---


@dataclass(frozen=True)
class Variante:
    nombre: str
    small_to_big: bool = False
    glosario: bool = False
    remisiones_adelante: bool = False
    remisiones_atras: bool = False
    k: int = K_BASE
    reescritura: bool = False  # E: buscar también con las reformulaciones del LLM
    reserva: int = 0  # E-reserva: puestos que siempre son de la búsqueda original

    @property
    def opciones(self) -> OpcionesEnriquecimiento:
        return OpcionesEnriquecimiento(
            glosario=self.glosario,
            remisiones_adelante=self.remisiones_adelante,
            remisiones_atras=self.remisiones_atras,
            glosario_max=settings.glosario_max,
            remisiones_max=settings.remisiones_max,
            glosario_reformulaciones_max=settings.glosario_reformulaciones_max,
        )


def parsear_variante(texto: str) -> Variante:
    """'A+B+C1+k8' -> Variante. Componentes: base, A, B, C1, C2, C (=C1+C2), D/k8, E, E-reserva."""
    partes = [p.strip() for p in texto.split("+") if p.strip()]
    if not partes:
        raise ValueError("variante vacía")
    marcas = {"A": False, "B": False, "C1": False, "C2": False, "K8": False, "E": False}
    reserva = False
    for p in partes:
        u = p.upper()
        if u == "BASE":
            continue
        if u == "C":
            marcas["C1"] = marcas["C2"] = True
        elif u == "D":
            marcas["K8"] = True
        elif u == "E-RESERVA":
            marcas["E"] = reserva = True
        elif u in marcas:
            marcas[u] = True
        else:
            raise ValueError(f"componente de variante desconocido: {p!r}")
    return Variante(
        nombre="+".join(partes),
        small_to_big=marcas["A"],
        glosario=marcas["B"],
        remisiones_adelante=marcas["C1"],
        remisiones_atras=marcas["C2"],
        k=K_D if marcas["K8"] else K_BASE,
        reescritura=marcas["E"],
        reserva=RESERVA_E if reserva else 0,
    )


def nombre_base(nombre: str) -> str:
    """Variante sin la reescritura: 'A+B+C+E-reserva' -> 'A+B+C' (con la que se compara)."""
    partes = [p for p in nombre.split("+") if p.strip().upper() not in ("E", "E-RESERVA")]
    return "+".join(partes) or "base"


# --- contexto final (puro, sin red) ---


def evaluar_contexto(
    fila: dict,
    citables: list,
    considerandos: list,
    variante: Variante,
    presupuesto: int,
    corpus: dict | None = None,
    glosario=None,
    remisiones=None,
    reformulaciones: Sequence[str] = (),
) -> dict:
    """Monta el contexto como el pipeline y lo describe: qué entra, qué se añade y qué expulsa
    el presupuesto (esenciales que estaban entre los candidatos y no caben)."""
    esenciales = set(fila["ids_esenciales"])
    anadidos = complementar(
        citables,
        fila["pregunta"],
        variante.opciones,
        corpus,
        glosario,
        remisiones,
        reformulaciones,
    )
    ctx = construir_contexto(citables + anadidos, considerandos, presupuesto)
    origen = {f.id: f.origen for f in citables + anadidos}
    en_ctx = [f.id for f in ctx.fragmentos]
    terminos: list[str] = []
    terminos_ref: list[str] = []
    anadido_ref: list[str] = []
    if variante.glosario:
        # Términos de la pregunta original y términos que SOLO salen de las reformulaciones.
        originales, extra = glosario_detectado(fila["pregunta"], reformulaciones, glosario)
        terminos = [t.termino for t in originales]
        terminos_ref = [t.termino for t in extra]
        ids_glosario = {f.id for f in anadidos if f.origen == "glosario"}
        anadido_ref = [t.termino for t in extra if t.id_fragmento in ids_glosario]
    return {
        "ids_contexto": en_ctx,
        "n_fragmentos": len(en_ctx),
        "caracteres": len(ctx.texto),
        "anadidos": [
            {"id": f.id, "origen": f.origen, "esencial": f.id in esenciales} for f in anadidos
        ],
        "expulsados": [
            {"id": i, "origen": origen[i]}
            for i in fila["ids_esenciales"]
            if i in origen and i not in en_ctx
        ],
        "terminos_glosario": terminos,
        "terminos_glosario_reformulaciones": terminos_ref,
        "glosario_anadido_de_reformulaciones": anadido_ref,
    }


def recuperar_pregunta(
    buscador, vector: list[float], vectores_extra: Sequence[list[float]], var: Variante
) -> dict:
    """Todas las búsquedas de UNA pregunta con una sola sesión (conexión) del buscador.

    Devuelve las recuperaciones de la pregunta original (`r20`, `rk`) y las que se usan para
    medir: `r20c` (k=20, combinada; ranking@20) y `rkc` (k de la variante, combinada, con la
    reserva de E-reserva; es lo que recibiría el LLM). Sin reformulaciones, combinada = original.
    """
    kc = settings.k_considerandos
    with buscador.sesion() as b:
        r20 = b.buscar(vector, K_AMPLIO, kc)
        rk = b.buscar(vector, var.k, kc)  # llamada tipo producción
        extra20 = [b.buscar(v, K_AMPLIO, kc) for v in vectores_extra]
        extrak = [b.buscar(v, var.k, kc) for v in vectores_extra]
    if not vectores_extra:
        return {"r20": r20, "rk": rk, "r20c": r20, "rkc": rk}
    return {
        "r20": r20,
        "rk": rk,
        "r20c": combinar([r20, *extra20], K_AMPLIO, kc),
        "rkc": combinar([rk, *extrak], var.k, kc, var.reserva),
    }


def metricas_contexto(filas: list[dict]) -> dict:
    """Cada fila: ids_relevantes, ids_esenciales y los campos de `evaluar_contexto`."""
    exp = {o: 0 for o in ORIGENES}
    for f in filas:
        for e in f["expulsados"]:
            exp[e["origen"]] += 1
    anadidos = [a for f in filas for a in f["anadidos"]]
    return {
        "n": len(filas),
        "esenciales": _media(
            [
                float(todos_esenciales_en_k(f["ids_esenciales"], f["ids_contexto"], 10**6))
                for f in filas
            ]
        ),
        "hit": _media(
            [float(hit_en_k(f["ids_relevantes"], f["ids_contexto"], 10**6)) for f in filas]
        ),
        "recall": _media(
            [recall_en_k(f["ids_relevantes"], f["ids_contexto"], 10**6) for f in filas]
        ),
        "fragmentos": _media([float(f["n_fragmentos"]) for f in filas]),
        "caracteres": _media([float(f["caracteres"]) for f in filas]),
        "expulsados": sum(exp.values()),
        "expulsados_por_origen": exp,
        "anadidos_esenciales": sum(1 for a in anadidos if a["esencial"]),
        "anadidos_no_esenciales": sum(1 for a in anadidos if not a["esencial"]),
    }


def metricas_contexto_por_tipo(filas: list[dict]) -> dict[str, dict]:
    res = {"global": metricas_contexto(filas)}
    for tipo in TIPOS_CON_IDS:
        sub = [f for f in filas if f["tipo"] == tipo]
        if sub:
            res[tipo] = metricas_contexto(sub)
    return res


def disparos_glosario(filas: list[dict]) -> dict[str, int]:
    """Nº de preguntas del golden en las que se dispara cada término (de más a menos)."""
    cuenta: dict[str, int] = {}
    for f in filas:
        for t in set(f.get("terminos_glosario", [])):
            cuenta[t] = cuenta.get(t, 0) + 1
    return dict(sorted(cuenta.items(), key=lambda kv: (-kv[1], kv[0])))


# --- ejecución ---


def _cargar_golden() -> list[dict]:
    spec = importlib.util.spec_from_file_location(
        "validar_golden", RAIZ / "evals/validar_golden.py"
    )
    vg = importlib.util.module_from_spec(spec)
    sys.modules["validar_golden"] = vg
    spec.loader.exec_module(vg)
    return vg.cargar_jsonl(GOLDEN)


def cargar_base(var: Variante, carpeta: Path = SALIDA) -> dict | None:
    """Resultado ya guardado de la variante sin reescritura (p. ej. A+B+C para A+B+C+E)."""
    ruta = carpeta / f"busqueda_{nombre_base(var.nombre)}.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None


def ejecutar(variantes: list[Variante]) -> list[dict]:
    """Una pasada por variante; los vectores de las preguntas se calculan una vez (caché)."""
    from app.embeddings.factory import crear_embedder
    from app.rag.recuperacion import BuscadorPostgres

    golden = _cargar_golden()
    embedder = crear_embedder()
    vectores = vectores_con_cache(
        [g["pregunta"] for g in golden], settings.embedding_model, embedder
    )
    # Reformulaciones y sus vectores: una vez para todas las variantes E (cachés en disco).
    reformulaciones: list[Reformulacion] = [Reformulacion() for _ in golden]
    vectores_ref: list[list[list[float]]] = [[] for _ in golden]
    if any(v.reescritura for v in variantes):
        from app.llm.factory import crear_reescritor

        reescritor = crear_reescritor()
        reformulaciones = reformulaciones_con_cache([g["pregunta"] for g in golden], reescritor)
        for i, r in enumerate(reformulaciones):
            vectores_ref[i] = vectores_con_cache(r.textos, settings.embedding_model, embedder)
        print(f"reformulaciones listas (modelo {reescritor.model})", flush=True)
    resultados = []
    for var in variantes:
        buscador = BuscadorPostgres(small_to_big=var.small_to_big)
        filas = []
        for g, v, ref, vref in zip(golden, vectores, reformulaciones, vectores_ref, strict=True):
            rec = recuperar_pregunta(buscador, v, vref if var.reescritura else [], var)
            r20, r20c, rkc = rec["r20"], rec["r20c"], rec["rkc"]
            ids20 = [f.id for f in r20c.citables]
            fila = {
                "id": g["id"],
                "pregunta": g["pregunta"],
                "tipo": g["tipo"],
                "debe_abstenerse": g["debe_abstenerse"],
                "afectada_omnibus": bool(g.get("afectada_omnibus")),
                "ids_relevantes": g["ids_relevantes"],
                "ids_esenciales": g["ids_esenciales"],
                # Barrera 1: SIEMPRE la similitud de la pregunta original.
                "similitud_max": round(r20.similitud_max, 4),
                "ranking5": [f.id for f in rkc.citables][:K_BASE]
                if var.reescritura
                else ids20[:K_BASE],
                "ranking20": ids20,
                "similitudes20": [round(f.similitud, 4) for f in r20c.citables],
                "k5_coincide_con_prefijo_k20": (
                    [f.id for f in rec["rk"].citables] == [f.id for f in r20.citables][: var.k]
                ),
            }
            if var.reescritura:
                fila["similitud_max_combinada"] = round(r20c.similitud_max, 4)
                fila["reformulaciones"] = ref.textos
                fila["reescritura"] = ref.a_dict()
            fila.update(
                evaluar_contexto(
                    fila,
                    rkc.citables,
                    rkc.considerandos,
                    var,
                    settings.presupuesto_contexto_caracteres,
                    reformulaciones=ref.textos if var.reescritura else (),
                )
            )
            filas.append(fila)
        resultados.append(
            construir_resultado(filas, settings.embedding_model, var, base=cargar_base(var))
        )
        print(f"variante {var.nombre}: listo", flush=True)
    return resultados


# --- reescritura: resumen y comparación con la variante sin reescritura (puros, sin red) ---


def _mediana(valores: list[float]) -> float | None:
    return statistics.median(valores) if valores else None


def resumen_reescritura(filas: list[dict]) -> dict:
    """Coste, latencia y calidad formal de la reescritura (todas las preguntas del golden)."""
    rs = [f["reescritura"] for f in filas if f.get("reescritura")]
    neuronas = [r["neuronas"] for r in rs if r.get("neuronas") is not None]
    return {
        "preguntas": len(rs),
        "con_reformulaciones": sum(1 for r in rs if r["textos"]),
        "sin_reformulaciones": sum(1 for r in rs if not r["textos"] and not r.get("error")),
        "con_error": sum(1 for r in rs if r.get("error")),
        "reformulaciones_total": sum(len(r["textos"]) for r in rs),
        "descartadas_total": sum(r.get("descartadas") or 0 for r in rs),
        "neuronas_total": sum(neuronas) if neuronas else None,
        "neuronas_media": _media(neuronas),
        "sin_dato_neuronas": len(rs) - len(neuronas),
        "latencia_media_ms": _media([float(r["latencia_ms"]) for r in rs]),
        "latencia_mediana_ms": _mediana([float(r["latencia_ms"]) for r in rs]),
        "tokens_salida_medio": _media(
            [float(r["tokens_salida"]) for r in rs if r.get("tokens_salida") is not None]
        ),
        "con_bloque_think": sum(1 for r in rs if r.get("bloque_think")),
    }


def _esenciales_ok(f: dict) -> bool:
    return todos_esenciales_en_k(f["ids_esenciales"], f["ids_contexto"], 10**6)


def comparar_con_base(filas: list[dict], base: dict) -> dict:
    """Compara una variante con reescritura frente a la misma sin reescritura (`base`, un
    resultado ya guardado): comprobación de la barrera 1, preguntas que ganan o pierden todos
    los esenciales en el contexto y, en concreto, las `directa` que empeoran."""
    por_id = {f["id"]: f for f in base["preguntas"]}
    comunes = [f for f in filas if f["id"] in por_id]
    distintas = [
        {"id": f["id"], "base": por_id[f["id"]]["similitud_max"], "variante": f["similitud_max"]}
        for f in comunes
        if round(f["similitud_max"], 4) != round(por_id[f["id"]]["similitud_max"], 4)
    ]
    ganan, pierden = [], []
    for f in comunes:
        if not f["ids_esenciales"]:
            continue
        antes, ahora = _esenciales_ok(por_id[f["id"]]), _esenciales_ok(f)
        if ahora and not antes:
            ganan.append({"id": f["id"], "tipo": f["tipo"]})
        elif antes and not ahora:
            pierden.append({"id": f["id"], "tipo": f["tipo"]})
    con_ids = [f for f in comunes if f["ids_esenciales"]]
    por_tipo = {}
    for tipo in TIPOS_CON_IDS:
        sub = [f for f in con_ids if f["tipo"] == tipo]
        if sub:
            por_tipo[tipo] = {
                "n": len(sub),
                "base": _media([float(_esenciales_ok(por_id[f["id"]])) for f in sub]),
                "variante": _media([float(_esenciales_ok(f)) for f in sub]),
            }
    return {
        "base": base.get("variante"),
        "preguntas_comunes": len(comunes),
        "barrera_identica": len(comunes) - len(distintas),
        "barrera_distintas": distintas,
        "ganan": ganan,
        "pierden": pierden,
        "directas_empeoran": [p["id"] for p in pierden if p["tipo"] == "directa"],
        "por_tipo": por_tipo,
    }


def _informe_c2() -> dict:
    """Candidatos hacia atrás del anexo III (local, sin red) y si art-6-ap-2 está entre ellos."""
    from app.rag.corpus import corpus_por_defecto
    from app.rag.enriquecimiento import remisiones_por_defecto
    from app.rag.remisiones import informe_atras

    ids = [i for i in corpus_por_defecto() if i.startswith("anx-III-")]
    rem = remisiones_por_defecto()
    return {
        "lineas": informe_atras(rem, ids),
        "art_6_ap_2": {
            x: (
                "elegido" if c[:1] == ["art-6-ap-2"] else "candidato" if "art-6-ap-2" in c else "no"
            )
            for x in ids
            for c in [rem.candidatos_atras(x)]
        },
    }


def construir_resultado(
    filas: list[dict], modelo: str, variante: Variante | None = None, base: dict | None = None
) -> dict:
    variante = variante or Variante("base")
    con_ids = [f for f in filas if f["ids_relevantes"]]
    sin_omnibus = [f for f in con_ids if not f["afectada_omnibus"]]
    fallos = []
    for f in con_ids:
        if not todos_esenciales_en_k(f["ids_esenciales"], f["ranking5"], K_BASE):
            pos = posiciones(f["ids_esenciales"], f["ranking20"])
            faltan = {i: pos[i] for i in f["ids_esenciales"] if i not in f["ranking5"]}
            fallos.append({"id": f["id"], "faltan": faltan})
    fallos_ctx = [
        {
            "id": f["id"],
            "faltan": [i for i in f["ids_esenciales"] if i not in f["ids_contexto"]],
        }
        for f in con_ids
        if not todos_esenciales_en_k(f["ids_esenciales"], f["ids_contexto"], 10**6)
    ]
    con_resp = [f["similitud_max"] for f in filas if not f["debe_abstenerse"]]
    sin_resp = [f["similitud_max"] for f in filas if f["debe_abstenerse"]]
    curva = curva_umbral(con_resp, sin_resp)
    res = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "variante": variante.nombre,
        "modelo_embeddings": modelo,
        "k": [K_BASE, K_AMPLIO],
        "k_contexto": variante.k,
        "presupuesto": settings.presupuesto_contexto_caracteres,
        "metricas": metricas_por_tipo(con_ids),
        "metricas_sin_omnibus": metricas_por_tipo(sin_omnibus),
        "contexto": metricas_contexto_por_tipo(con_ids),
        "fallos": fallos,
        "fallos_contexto": fallos_ctx,
        "disparos_glosario": disparos_glosario(filas),
        "curva_umbral": curva,
        "umbral_config": settings.umbral_similitud,
        "umbral_recomendado": recomendar_umbral(curva),
        "k5_coincide_con_prefijo_k20": sum(f["k5_coincide_con_prefijo_k20"] for f in filas),
        "preguntas": filas,
    }
    if variante.remisiones_atras:
        res["informe_c2"] = _informe_c2()
    if variante.reescritura:
        res["reserva_original"] = variante.reserva
        res["modelo_reescritura"] = settings.reescritura_model
        res["reescritura"] = resumen_reescritura(filas)
        res["comparacion"] = (
            comparar_con_base(filas, base)
            if base is not None
            else {"base": nombre_base(variante.nombre), "disponible": False}
        )
    return res


# --- informe .md ---


def _f(x: float | None) -> str:
    return "—" if x is None else f"{x:.3f}"


def _tabla_metricas(m: dict) -> list[str]:
    out = ["| grupo | n | hit@5 | recall@5 | esenciales@5 | MRR |", "|---|---|---|---|---|---|"]
    for grupo, v in m.items():
        out.append(
            f"| {grupo} | {v['n']} | {_f(v['hit@5'])} | {_f(v['recall@5'])} | "
            f"{_f(v['esenciales@5'])} | {_f(v['mrr'])} |"
        )
    return out


def _exp(v: dict) -> str:
    o = v["expulsados_por_origen"]
    return f"{v['expulsados']} ({o['busqueda']}/{o['glosario']}/{o['remision']})"


def _tabla_contexto(m: dict) -> list[str]:
    out = [
        "| grupo | n | esenciales | hit | recall | fragmentos | caracteres | "
        "expulsados (búsq./glos./remis.) | añadidos esenc./no esenc. |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for grupo, v in m.items():
        out.append(
            f"| {grupo} | {v['n']} | {_f(v['esenciales'])} | {_f(v['hit'])} | {_f(v['recall'])} | "
            f"{v['fragmentos']:.1f} | {v['caracteres']:.0f} | {_exp(v)} | "
            f"{v['anadidos_esenciales']}/{v['anadidos_no_esenciales']} |"
        )
    return out


def _seccion_ruido(res: dict) -> list[str]:
    filas = [f for f in res["preguntas"] if f["anadidos"]]
    L = ["## Fragmentos añadidos (ruido)", ""]
    if not filas:
        return L + ["Ninguna pregunta recibió fragmentos añadidos.", ""]
    L += [
        "Por pregunta: fragmentos añadidos por glosario/remisiones que eran esenciales (★) y "
        "los que no.",
        "",
        "| id | tipo | esenciales añadidos | no esenciales añadidos |",
        "|---|---|---|---|",
    ]
    for f in filas:
        esc = ", ".join(f"★`{a['id']}` ({a['origen']})" for a in f["anadidos"] if a["esencial"])
        no = ", ".join(f"`{a['id']}` ({a['origen']})" for a in f["anadidos"] if not a["esencial"])
        L.append(f"| {f['id']} | {f['tipo']} | {esc or '—'} | {no or '—'} |")
    return L + [""]


def _seccion_glosario(res: dict) -> list[str]:
    L = ["## Disparos del glosario (preguntas del golden en las que salta cada término)", ""]
    if not res["disparos_glosario"]:
        return L + ["Ningún término se disparó.", ""]
    n = len(res["preguntas"])
    L += ["| término | preguntas | de |", "|---|---|---|"]
    L += [f"| {t} | {c} | {n} |" for t, c in res["disparos_glosario"].items()]
    return L + [""]


def _seccion_c2(res: dict) -> list[str]:
    info = res["informe_c2"]
    L = [
        "## Candidatos hacia atrás para el anexo III (C2)",
        "",
        "Por fragmento del anexo III: remisiones «puras» ordenadas por texto más corto; en negrita "
        "el elegido (1 por fragmento). Sin ajustes a la heurística.",
        "",
        *info["lineas"],
        "",
        "¿`art-6-ap-2` entre los candidatos? "
        + ", ".join(f"`{x}`: {v}" for x, v in info["art_6_ap_2"].items()),
        "",
    ]
    return L


def _corto(texto: str, n: int = 90) -> str:
    texto = texto.replace("|", "/")
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def _seccion_reescritura(res: dict) -> list[str]:
    s = res["reescritura"]
    neuronas = (
        "n/d"
        if s["neuronas_total"] is None
        else f"{s['neuronas_total']:.1f} en total ({_f(s['neuronas_media'])} por pregunta"
        + (f"; {s['sin_dato_neuronas']} sin dato" if s["sin_dato_neuronas"] else "")
        + ")"
    )
    reserva = res.get("reserva_original", 0)
    L = [
        "## Reescritura de consultas",
        "",
        f"Modelo `{res.get('modelo_reescritura', '?')}`. Combinación por similitud máxima por "
        f"fragmento, recortada a k = {res.get('k_contexto', K_BASE)}"
        + (
            f"; **reserva**: los {reserva} primeros puestos son siempre de la búsqueda original."
            if reserva
            else "."
        ),
        "La barrera 1 (curva del umbral) usa solo la similitud de la pregunta original.",
        "",
        f"- Preguntas: {s['preguntas']} · con reformulaciones: {s['con_reformulaciones']} · "
        f"lista vacía: {s['sin_reformulaciones']} · con error (se siguió con la original): "
        f"{s['con_error']}",
        f"- Reformulaciones válidas: {s['reformulaciones_total']} · descartadas por validación "
        f"(artículos con número, duplicadas, longitud): {s['descartadas_total']}",
        f"- Neuronas de la reescritura: {neuronas}",
        f"- Latencia: media {_f(s['latencia_media_ms'])} ms, mediana "
        f"{_f(s['latencia_mediana_ms'])} ms (de la llamada al LLM, sin embeddings ni búsquedas)",
        f"- Tokens de salida medios: {_f(s['tokens_salida_medio'])} · respuestas con bloque "
        f"`<think>`: {s['con_bloque_think']}",
        "",
        "Para revisarlas a mano (`sim` = similitud máxima de la pregunta original → de la "
        "combinación):",
        "",
        "| id | tipo | pregunta | reformulaciones | sim | error |",
        "|---|---|---|---|---|---|",
    ]
    for f in res["preguntas"]:
        r = f.get("reescritura") or {}
        refs = "<br>".join(f"{i}. {_corto(t, 160)}" for i, t in enumerate(r.get("textos", []), 1))
        L.append(
            f"| {f['id']} | {f['tipo']} | {_corto(f['pregunta'])} | {refs or '—'} | "
            f"{f['similitud_max']:.3f} → {f.get('similitud_max_combinada', f['similitud_max']):.3f}"
            f" | {r.get('error') or '—'} |"
        )
    L.append("")
    L += _seccion_comparacion(res)
    L += _seccion_glosario_reformulaciones(res)
    return L


def _seccion_comparacion(res: dict) -> list[str]:
    c = res["comparacion"]
    L = [f"## Frente a `{c['base']}` (misma variante sin reescritura)", ""]
    if c.get("disponible") is False:
        return L + [
            f"No hay `busqueda_{c['base']}.json` en `evals/resultados/`: ejecuta primero esa "
            "variante para poder comparar.",
            "",
        ]
    n, ident = c["preguntas_comunes"], c["barrera_identica"]
    L += [
        f"**Barrera 1**: similitud de la pregunta original idéntica a la de `{c['base']}` en "
        f"{ident} de {n} preguntas"
        + (
            "."
            if ident == n
            else " — ⚠ DIFIEREN: "
            + ", ".join(
                f"{d['id']} ({d['base']} → {d['variante']})" for d in c["barrera_distintas"]
            )
        ),
        "",
    ]
    if c["directas_empeoran"]:
        L += [
            "**⚠ Directas que empeoran** (tenían todos los esenciales en el contexto y ya no): "
            + ", ".join(c["directas_empeoran"]),
            "",
        ]
    else:
        L += ["**Ninguna pregunta `directa` empeora.**", ""]
    L += [
        "Esenciales en el contexto final por tipo:",
        "",
        "| tipo | n | sin reescritura | con reescritura |",
        "|---|---|---|---|",
    ]
    for tipo, v in c["por_tipo"].items():
        L.append(f"| {tipo} | {v['n']} | {_f(v['base'])} | {_f(v['variante'])} |")
    L += [
        "",
        "Preguntas que **ganan** todos los esenciales: "
        + (", ".join(f"{p['id']} ({p['tipo']})" for p in c["ganan"]) or "ninguna"),
        "",
        "Preguntas que **pierden** algún esencial: "
        + (", ".join(f"{p['id']} ({p['tipo']})" for p in c["pierden"]) or "ninguna"),
        "",
    ]
    return L


def _seccion_glosario_reformulaciones(res: dict) -> list[str]:
    L = [
        "## Glosario con reformulaciones",
        "",
        "Términos de la pregunta original (hasta "
        f"{settings.glosario_max}) y, como máximo {settings.glosario_reformulaciones_max}, "
        "definiciones que solo salen de las reformulaciones (la original tiene prioridad).",
        "",
    ]
    filas = [
        f
        for f in res["preguntas"]
        if f.get("terminos_glosario") or f.get("terminos_glosario_reformulaciones")
    ]
    if not filas:
        return L + ["Ningún término se disparó.", ""]
    L += [
        "| id | tipo | de la original | solo en reformulaciones | añadido por reformulaciones |",
        "|---|---|---|---|---|",
    ]
    for f in filas:
        L.append(
            f"| {f['id']} | {f['tipo']} | {', '.join(f['terminos_glosario']) or '—'} | "
            f"{', '.join(f.get('terminos_glosario_reformulaciones', [])) or '—'} | "
            f"{', '.join(f.get('glosario_anadido_de_reformulaciones', [])) or '—'} |"
        )
    return L + [""]


def generar_md(res: dict) -> str:
    por_id = {f["id"]: f for f in res["preguntas"]}
    L = [f"# Evaluación de la búsqueda (sin LLM) — variante `{res.get('variante', 'base')}`", ""]
    L += [
        f"Generado {res['generado']} · embeddings `{res['modelo_embeddings']}` · "
        f"k = {res['k'][0]} y {res['k'][1]} (artículos + anexos); contexto con "
        f"k = {res.get('k_contexto', K_BASE)} y presupuesto de {res.get('presupuesto', '?')} "
        "caracteres. 🅾 = pregunta afectada por el AI Omnibus, que el corpus no incluye.",
        "",
    ]
    if "contexto" in res:
        L += [
            "## Contexto final (métrica principal)",
            "",
            "Lo que recibiría el LLM tras `construir_contexto`. «esenciales» = fracción de "
            "preguntas con TODOS los esenciales en el contexto; «expulsados» = esenciales que "
            "estaban entre los candidatos y no caben en el presupuesto, por origen.",
            "",
            *_tabla_contexto(res["contexto"]),
            "",
        ]
        if res.get("fallos_contexto"):
            L += ["Esenciales que faltan en el contexto final:", ""]
            L += [
                f"- {fa['id']}{' 🅾' if por_id[fa['id']]['afectada_omnibus'] else ''} "
                f"({por_id[fa['id']]['tipo']}): " + ", ".join(f"`{i}`" for i in fa["faltan"])
                for fa in res["fallos_contexto"]
            ]
            L.append("")
        L += _seccion_ruido(res)
        if res.get("variante", "base") != "base" and "B" in res["variante"].upper().split("+"):
            L += _seccion_glosario(res)
        if "informe_c2" in res:
            L += _seccion_c2(res)
        if "reescritura" in res:
            L += _seccion_reescritura(res)
    L += [
        "## Métricas de la búsqueda (preguntas con ids_relevantes)",
        "",
        *_tabla_metricas(res["metricas"]),
        "",
        "Excluyendo las preguntas 🅾:",
        "",
        *_tabla_metricas(res["metricas_sin_omnibus"]),
        "",
        "## Fallos (faltan esenciales en el top 5)",
        "",
    ]
    if res["fallos"]:
        L += [
            "| id | tipo | pregunta | esenciales que faltan (posición en top 20) |",
            "|---|---|---|---|",
        ]
        for fa in res["fallos"]:
            p = por_id[fa["id"]]
            marca = " 🅾" if p["afectada_omnibus"] else ""
            falt = ", ".join(
                f"`{i}`: {pos if pos else 'no aparece'}" for i, pos in fa["faltan"].items()
            )
            L.append(
                f"| {fa['id']}{marca} | {p['tipo']} | {p['pregunta'].replace('|', '/')} | {falt} |"
            )
    else:
        L.append("Ninguno.")
    L += ["", "## Calibración del umbral", ""]
    L += _seccion_umbral(res, por_id)
    n = len(res["preguntas"])
    L += [
        "",
        "## Comprobación del índice aproximado (HNSW)",
        "",
        f"El top k de la búsqueda con k={res.get('k_contexto', K_BASE)} coincide con el prefijo de "
        f"la de k=20 en {res['k5_coincide_con_prefijo_k20']} de {n} preguntas. Las métricas @5 y "
        "las posiciones de los fallos y el MRR usan la búsqueda con k=20.",
    ]
    return "\n".join(L) + "\n"


def _seccion_umbral(res: dict, por_id: dict) -> list[str]:
    filas = res["preguntas"]
    rec = res["umbral_recomendado"]
    con = sorted((f for f in filas if not f["debe_abstenerse"]), key=lambda f: f["similitud_max"])
    sin = sorted((f for f in filas if f["debe_abstenerse"]), key=lambda f: -f["similitud_max"])
    L = []
    if rec is None:
        L.append("Ningún umbral del rango cumple el criterio.")
    else:
        c = next(x for x in res["curva_umbral"] if x["umbral"] == rec)
        inj = [f"{f['id']} ({f['similitud_max']:.3f})" for f in con if f["similitud_max"] < rec]
        acep = [f"{f['id']} ({f['similitud_max']:.3f})" for f in sin if f["similitud_max"] >= rec]
        L += [
            f"**Recomendado: {rec:.2f}** — entre los umbrales con el mínimo de rechazos "
            f"injustos, el más alto. En ese punto: {c['rechazos_injustos']} "
            f"rechazos injustos ({', '.join(inj) or 'ninguno'}) y {c['aceptaciones']} "
            f"aceptaciones indebidas ({', '.join(acep) or 'ninguna'}). Subir más el umbral "
            "rechazaría más preguntas legítimas; bajarlo solo deja pasar más preguntas sin "
            "respuesta (que la barrera 2, la verificación de citas, aún puede frenar).",
            "",
            f"Similitud máxima de las {len(con)} preguntas con respuesta: mín. "
            f"{con[0]['similitud_max']:.3f}, máx. {con[-1]['similitud_max']:.3f}. "
            f"De las {len(sin)} sin respuesta: mín. {sin[-1]['similitud_max']:.3f}, máx. "
            f"{sin[0]['similitud_max']:.3f}.",
            "",
        ]
    L += ["| umbral | rechazos injustos | aceptaciones |", "|---|---|---|"]
    for c in res["curva_umbral"]:
        mark = " ← recomendado" if c["umbral"] == rec else ""
        L.append(f"| {c['umbral']:.2f}{mark} | {c['rechazos_injustos']} | {c['aceptaciones']} |")
    L += [
        "",
        "### Similitud máxima por pregunta",
        "",
        "| id | tipo | sim_max | debe abstenerse |",
        "|---|---|---|---|",
    ]
    for f in sorted(filas, key=lambda f: f["similitud_max"]):
        marca = " 🅾" if f["afectada_omnibus"] else ""
        L.append(
            f"| {f['id']}{marca} | {f['tipo']} | {f['similitud_max']:.3f} | "
            f"{'sí' if f['debe_abstenerse'] else 'no'} |"
        )
    return L


# --- comparativa ---


def _orden_variante(nombre: str) -> tuple[int, str]:
    return (VARIANTES_TODAS.index(nombre), "") if nombre in VARIANTES_TODAS else (99, nombre)


def generar_comparativa(resultados: list[dict]) -> str:
    """Tabla con todas las variantes (sin red). Ignora resultados sin métricas de contexto."""
    validos = sorted(
        (r for r in resultados if "contexto" in r), key=lambda r: _orden_variante(r["variante"])
    )
    L = [
        "# Comparativa de variantes de búsqueda",
        "",
        "Métrica principal: **esenciales en el contexto final** (fracción de preguntas con todos "
        "los esenciales en lo que recibiría el LLM), global y por tipo. «expulsados» = esenciales "
        "que el presupuesto deja fuera (búsqueda/glosario/remisión). «añadidos» = fragmentos "
        "añadidos por glosario o remisiones que eran esenciales / no lo eran. «umbral» = "
        "rechazos injustos y aceptaciones indebidas con el umbral configurado.",
        "",
    ]
    if not validos:
        return "\n".join(L + ["Sin resultados con métricas de contexto todavía.", ""])
    L += [
        "| variante | esenciales ctx | directa | coloquial | caso_concreto | hit ctx | "
        "recall ctx | fragm. | caract. | expulsados | añadidos | esenciales@5 | MRR | "
        "umbral recomendado | umbral config. (inj./acep.) |",
        "|" + "---|" * 15,
    ]
    for r in validos:
        c, m = r["contexto"], r["metricas"]["global"]
        g = c["global"]
        cfg = next((x for x in r["curva_umbral"] if x["umbral"] == r["umbral_config"]), None)
        umbral = f"{cfg['rechazos_injustos']}/{cfg['aceptaciones']}" if cfg else "—"
        rec = r["umbral_recomendado"]
        L.append(
            f"| `{r['variante']}` | {_f(g['esenciales'])} | "
            f"{_f(c.get('directa', {}).get('esenciales'))} | "
            f"{_f(c.get('coloquial', {}).get('esenciales'))} | "
            f"{_f(c.get('caso_concreto', {}).get('esenciales'))} | {_f(g['hit'])} | "
            f"{_f(g['recall'])} | {g['fragmentos']:.1f} | {g['caracteres']:.0f} | {_exp(g)} | "
            f"{g['anadidos_esenciales']}/{g['anadidos_no_esenciales']} | "
            f"{_f(m['esenciales@5'])} | {_f(m['mrr'])} | "
            f"{'—' if rec is None else f'{rec:.2f}'} | {r['umbral_config']:.2f}: {umbral} |"
        )
    L.append("")
    # Variantes con reescritura: la barrera 1 y las directas, a la vista junto a la tabla.
    for r in validos:
        c = r.get("comparacion")
        if not c or c.get("disponible") is False:
            continue
        aviso = (
            f"⚠ directas que empeoran: {', '.join(c['directas_empeoran'])}"
            if c["directas_empeoran"]
            else "ninguna directa empeora"
        )
        barrera = (
            "barrera 1 idéntica"
            if c["barrera_identica"] == c["preguntas_comunes"]
            else f"⚠ barrera 1 distinta en {c['preguntas_comunes'] - c['barrera_identica']}"
        )
        L.append(f"- `{r['variante']}` frente a `{c['base']}`: {aviso}; {barrera}.")
    if any(r.get("comparacion") for r in validos):
        L.append("")
    return "\n".join(L)


def cargar_resultados(carpeta: Path = SALIDA) -> list[dict]:
    return [
        json.loads(p.read_text(encoding="utf-8")) for p in sorted(carpeta.glob("busqueda_*.json"))
    ]


def escribir_resultado(res: dict, carpeta: Path = SALIDA) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = f"busqueda_{res['variante']}"
    (carpeta / f"{nombre}.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    (carpeta / f"{nombre}.md").write_text(generar_md(res), encoding="utf-8", newline="\n")


def escribir_comparativa(carpeta: Path = SALIDA) -> None:
    (carpeta / "comparativa.md").write_text(
        generar_comparativa(cargar_resultados(carpeta)), encoding="utf-8", newline="\n"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--variante", action="append", help="p. ej. base, A, A+B+C, A+B+C+k8")
    ap.add_argument("--todas", action="store_true", help=f"todas: {', '.join(VARIANTES_TODAS)}")
    ap.add_argument("--comparativa", action="store_true", help="solo regenera comparativa.md")
    args = ap.parse_args(argv)

    if not args.comparativa:
        nombres = VARIANTES_TODAS if args.todas else (args.variante or ["base"])
        try:
            variantes = [parsear_variante(n) for n in nombres]
        except ValueError as e:
            ap.error(str(e))
        for res in ejecutar(variantes):
            escribir_resultado(res)
            print(f"escrito evals/resultados/busqueda_{res['variante']}.{{json,md}}")
    escribir_comparativa()
    print("escrito evals/resultados/comparativa.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
