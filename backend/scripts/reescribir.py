"""Prueba manual de la reescritura de consultas (llama a Cloudflare; NO usa Neon).

Sirve para comprobar el formato real de petición/respuesta del modelo de reescritura (por
defecto @cf/qwen/qwen3-30b-a3b-fp8): si la respuesta trae un bloque <think>, cuántos tokens de
salida consume, de qué ruta sale el texto y qué reformulaciones pasan la validación.

Uso (desde backend/):
    uv run python scripts/reescribir.py "Tengo un chatbot en mi tienda, ¿tengo que avisar?"
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "backend"))

from app.config import settings  # noqa: E402
from app.llm.base import LLMError  # noqa: E402
from app.llm.factory import crear_reescritor  # noqa: E402
from app.schemas import limpiar_pregunta  # noqa: E402


class Capturador:
    """Envuelve el LLM y guarda la última respuesta/error crudos para mostrarlos después."""

    def __init__(self, llm) -> None:
        self._llm = llm
        self.model = llm.model
        self.respuesta = None
        self.error: LLMError | None = None

    @property
    def diagnostico(self):
        return getattr(self._llm, "diagnostico", {})

    def generar(self, system, usuario, esquema):
        try:
            self.respuesta = self._llm.generar(system, usuario, esquema)
        except LLMError as e:
            self.error = e
            raise
        return self.respuesta


def main() -> None:
    parser = argparse.ArgumentParser(description="Reformula una pregunta (solo Cloudflare).")
    parser.add_argument("pregunta")
    parser.add_argument("--debug", action="store_true", help="muestra los code points no ASCII")
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="replace")

    pregunta = limpiar_pregunta(args.pregunta)[:1000]
    try:
        reescritor = crear_reescritor()
    except LLMError as e:
        sys.exit(f"Error: {e}")
    captura = Capturador(reescritor._llm)
    reescritor._llm = captura

    print(f"Modelo: {reescritor.model}")
    print(
        f"reasoning_effort: {settings.reescritura_reasoning_effort or '(no se envía)'}"
        f" · /no_think: {'sí' if settings.reescritura_no_think else 'no'}"
        f" · max_tokens: {settings.reescritura_max_tokens}"
    )
    print(f"Mensaje de usuario enviado:\n{reescritor.mensaje(pregunta)}\n")

    r = reescritor.reformular(pregunta)
    d = captura.diagnostico
    if captura.error:
        print(f"LLMError: {captura.error}")
    print(f"Claves de result: {d.get('claves')}")
    print(f"Ruta del texto:   {d.get('ruta', '(no reconocida)')}")
    print(f"finish/status:    {d.get('finish')}")
    print(f"usage:            {d.get('usage')}")
    print(f"¿bloque <think> en el contenido?: {r.bloque_think}")
    print(f"razonamiento aparte (caracteres): {d.get('razonamiento_chars', 'sin ítems')}")
    print(f"Tokens: entrada={r.tokens_entrada} salida={r.tokens_salida}")
    neuronas = "n/d" if r.neuronas is None else f"{r.neuronas:.2f}"
    print(f"Neuronas≈{neuronas} · latencia={r.latencia_ms} ms")
    if captura.respuesta is not None:
        print(f"Texto (tras quitar <think>), primeros 400: {captura.respuesta.texto[:400]!r}")
    print(f"\nError de la reescritura: {r.error or 'ninguno'}")
    print(f"Reformulaciones descartadas por validación: {r.descartadas}")
    print(f"Reformulaciones válidas ({len(r.textos)}):")
    for t in r.textos:
        print(f"  - {t}")


if __name__ == "__main__":
    main()
