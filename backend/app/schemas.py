"""Modelos de la API: entrada (`PreguntaIn`) y salida (`RespuestaOut`) de POST /preguntar."""

import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field, field_validator

AVISO_LEGAL = (
    "Esta información se basa únicamente en el texto del Reglamento (UE) 2024/1689 y "
    "no constituye asesoramiento legal. Consulta a un profesional cualificado."
)

MENSAJE_SIN_INFORMACION = (
    "No he encontrado esto en el Reglamento (UE) 2024/1689. Solo puedo responder preguntas "
    "sobre el texto de ese Reglamento y no he localizado información relevante sobre tu "
    "pregunta en él. Prueba a reformularla o consulta directamente el texto oficial."
)

LONGITUD_MAXIMA_PREGUNTA = 1000


def _a_espacio(c: str) -> bool:
    """Espacios de cualquier tipo: Zs (U+00A0, U+202F, U+2009...), Zl/Zp, saltos, tabuladores,
    separadores Cc (U+0085...) y U+200B (zero-width space, Cf), que SEPARA palabras."""
    return c.isspace() or unicodedata.category(c) == "Zs" or c == "​"


def limpiar_pregunta(texto: str) -> str:
    """Todo espacio (ver `_a_espacio`) pasa a espacio normal; el resto de caracteres de control
    (Cc) y de formato (Cf: ZWJ/ZWNJ, word joiner, soft hyphen, marcas bidireccionales, BOM) se
    eliminan, y se colapsan los espacios.

    Eliminar un espacio unido a su vecino fusionaba palabras («notificar a» -> «notificara»).
    U+200B no se elimina sin más por esa razón; los demás Cf no separan palabras (unen o no
    se ven), así que quitarlos es correcto."""
    texto = "".join(
        " " if _a_espacio(c) else c
        for c in texto
        if _a_espacio(c) or unicodedata.category(c) not in ("Cc", "Cf")
    )
    return re.sub(r" {2,}", " ", texto).strip()


class PreguntaIn(BaseModel):
    pregunta: str = Field(min_length=1, max_length=LONGITUD_MAXIMA_PREGUNTA)

    @field_validator("pregunta", mode="before")
    @classmethod
    def _limpiar(cls, v: object) -> object:
        return limpiar_pregunta(v) if isinstance(v, str) else v


class CitaLiteralOut(BaseModel):
    # Tramo del texto del fragmento tal como está en la base de datos (no la cadena del modelo).
    texto: str
    cita: int  # `n` del fragmento del que sale (está en `citas` de la afirmación)


class AfirmacionOut(BaseModel):
    texto: str
    citas: list[int]
    # Prueba que la evidencia existe en el fragmento, NO que la afirmación la parafrasee fielmente.
    cita_literal: CitaLiteralOut


class CitaOut(BaseModel):
    n: int
    id: str
    cita: str
    tipo: str
    url: str


class MetaOut(BaseModel):
    modelo: str
    latencia_ms: int
    similitud_max: float


class RespuestaOut(BaseModel):
    estado: Literal["respondida", "sin_informacion"]
    afirmaciones: list[AfirmacionOut]
    citas: list[CitaOut]
    mensaje: str | None = None  # solo en sin_informacion: explica el límite del asistente
    aviso_legal: str = AVISO_LEGAL
    meta: MetaOut
