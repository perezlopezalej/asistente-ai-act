"""Envoltorio transparente de un LLM que guarda cada respuesta bruta (para las evaluaciones)."""

from typing import Any

from app.llm.base import LLM, RespuestaLLM


class LLMRegistrador:
    """Delega en `llm` y guarda las `RespuestaLLM` tal como llegaron (texto bruto y tokens).

    El pipeline descarta el texto del modelo tras parsearlo; la evaluación de respuestas
    necesita el bruto (caracteres invisibles, espacios omitidos...) sin tocar el LLM real.
    Si la llamada falla, la excepción sube igual y no se registra nada de esa llamada.
    """

    def __init__(self, llm: LLM) -> None:
        self._llm = llm
        self.model = llm.model
        self.respuestas: list[RespuestaLLM] = []

    @property
    def diagnostico(self) -> dict[str, Any]:
        return getattr(self._llm, "diagnostico", {})

    def generar(self, system: str, usuario: str, esquema: dict[str, Any]) -> RespuestaLLM:
        respuesta = self._llm.generar(system, usuario, esquema)
        self.respuestas.append(respuesta)
        return respuesta

    def vaciar(self) -> list[RespuestaLLM]:
        """Devuelve lo registrado hasta ahora y empieza de cero (una pregunta = una tanda)."""
        registradas, self.respuestas = self.respuestas, []
        return registradas
