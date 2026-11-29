"""Remisiones (experimento C): fragmentos que el TEXTO LEGAL vincula explícitamente.

Las aristas se extraen de las referencias literales del propio texto («artículo 6, apartado 2»,
«anexo III, punto 5», «apartado 2» dentro del mismo artículo…) y se guardan versionadas en
`data/processed/remisiones.json` con la frase literal. NUNCA se derivan de fallos del golden.

Política de selección (fijada antes de mirar resultados; también escrita en el JSON):
  * hacia delante (C1): si X está recuperado, se añaden los destinos que X cita y que resuelven
    a UN solo fragmento (apartado/punto exacto), como máximo `MAX_ADELANTE_POR_ORIGEN` por X.
  * hacia atrás (C2): si X está recuperado, se añade 1 fragmento S que cite X (o su anexo o
    artículo completo) y cuyas únicas referencias externas sean a la unidad de X («remisión
    pura»); entre los candidatos, el de texto más corto. Es una heurística.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

from app.config import RAIZ
from app.rag.recuperacion import Fragmento

REMISIONES_JSON = RAIZ / "data" / "processed" / "remisiones.json"
MAX_ADELANTE_POR_ORIGEN = 5

POLITICA = {
    "origen_de_las_reglas": (
        "Referencias explícitas del texto del Reglamento extraídas automáticamente; cada arista "
        "lleva la frase literal. Ninguna regla se deriva de preguntas o fallos del golden."
    ),
    "adelante": (
        "Si el fragmento X está recuperado, se añaden los destinos que X cita y que resuelven a "
        f"un único fragmento (máx. {MAX_ADELANTE_POR_ORIGEN} por X)."
    ),
    "atras": (
        "Si X está recuperado, se añade un fragmento S que cita X (o su anexo/artículo entero) y "
        "cuyas únicas referencias externas son a la unidad (artículo/anexo) de X; entre los "
        "candidatos, el de texto más corto. Heurística, no regla del texto."
    ),
}

_LISTA = r"\d+(?:\s*(?:,|y|o|a)\s*\d+)*"
_ART = re.compile(rf"(?i:art[ií]culos?)\s+({_LISTA})(?:,\s*(?i:apartado|punto)\s+(\d+))?")
_ANX = re.compile(
    r"(?i:anexos?)\s+([IVX]+(?:\s*(?:,|y|o)\s*[IVX]+\b)*)\b"
    r"(?:,\s*(?i:secci[oó]n)\s+([A-Z0-9]+)\b)?(?:,\s*(?i:punto)\s+(\d+))?"
)
_APARTADO = re.compile(
    rf"(?i:apartados?)\s+({_LISTA})(?:\s+del\s+(?i:art[ií]culo)\s+(\d+)|\s+del\s+presente\s+art)?"
)
# «artículo 6 del Reglamento (UE) 2016/679», «artículo 3, punto 7, de la Directiva…»: no es nuestro.
_EXTERNO = re.compile(
    r"^(?:\s*,\s*(?:párrafo|letra|punto|apartado)[^,;()]{0,25})*\s*,?\s+"
    r"(?:del|de la|de los|de las)\s+"
    r"(?:Reglamentos?\s*\(|Directivas?\b|Tratado|TFUE|Decisi[oó]n|Carta|Convenio)"
)


@dataclass(frozen=True)
class Arista:
    origen: str
    frase: str  # literal tal y como aparece en el texto del origen
    destinos: tuple[str, ...]


def _numeros(lista: str) -> list[str]:
    """«8 a 15» -> 8…15; «5 y 6» -> 5, 6."""
    tokens = re.findall(r"\d+|,|y|o|a", lista)
    nums: list[str] = []
    for i, tok in enumerate(tokens):
        if not tok.isdigit():
            continue
        if nums and i >= 2 and tokens[i - 1] == "a" and tokens[i - 2].isdigit():
            nums += [str(n) for n in range(int(nums[-1]) + 1, int(tok) + 1)]
        else:
            nums.append(tok)
    return nums


class _Indice:
    """Resolución de referencias a ids del corpus."""

    def __init__(self, corpus: dict[str, Fragmento]) -> None:
        self.corpus = corpus
        self.articulos: dict[str, list[str]] = {}
        self.anexos: dict[str, list[str]] = {}
        for f in corpus.values():
            destino = self.articulos if f.tipo == "articulo" else self.anexos
            destino.setdefault(f.numero, []).append(f.id)

    def articulo(self, n: str, ap: str | None) -> list[str]:
        if ap:
            i = f"art-{n}-ap-{ap}"
            return [i] if i in self.corpus else []
        return list(self.articulos.get(n, []))

    def anexo(self, n: str, sec: str | None, punto: str | None) -> list[str]:
        ids = self.anexos.get(n, [])
        if punto:
            return [
                i for i in ids if i.endswith(f"-p-{punto}") and (not sec or f"-sec-{sec}-" in i)
            ]
        if sec:
            return [i for i in ids if f"-sec-{sec}" in i]
        return list(ids)


def unidad(f: Fragmento) -> str:
    """Artículo o anexo al que pertenece un fragmento ('art-6', 'anx-III')."""
    return f"{'art' if f.tipo == 'articulo' else 'anx'}-{f.numero}"


def _es_externa(texto: str, fin: int) -> bool:
    return bool(_EXTERNO.match(texto[fin : fin + 120]))


def extraer_aristas(corpus: dict[str, Fragmento]) -> list[Arista]:
    idx = _Indice(corpus)
    aristas: list[Arista] = []
    vistas: set[tuple[str, str, tuple[str, ...]]] = set()

    def anadir(origen: Fragmento, frase: str, destinos: list[str]) -> None:
        destinos = [d for d in destinos if d != origen.id]
        clave = (origen.id, frase, tuple(destinos))
        if destinos and clave not in vistas:
            vistas.add(clave)
            aristas.append(Arista(origen.id, frase, tuple(destinos)))

    for f in corpus.values():
        t = f.texto
        ocupados: list[tuple[int, int]] = []
        for m in _ART.finditer(t):
            ocupados.append(m.span())
            if _es_externa(t, m.end()):
                continue
            nums = _numeros(m.group(1))
            if len(nums) == 1:
                anadir(f, m.group(0), idx.articulo(nums[0], m.group(2)))
            else:
                for n in nums:
                    anadir(f, m.group(0), idx.articulo(n, None))
        for m in _ANX.finditer(t):
            ocupados.append(m.span())
            if _es_externa(t, m.end()):
                continue
            romanos = re.findall(r"[IVX]+", m.group(1))
            sec, punto = (m.group(2), m.group(3)) if len(romanos) == 1 else (None, None)
            for r in romanos:
                anadir(f, m.group(0), idx.anexo(r, sec, punto))
        if f.tipo != "articulo":
            continue  # «apartado» en un anexo no remite a apartados de artículo
        for m in _APARTADO.finditer(t):
            if any(a <= m.start() < b for a, b in ocupados) or _es_externa(t, m.end()):
                continue
            n_art = m.group(2) or f.numero
            for ap in _numeros(m.group(1)):
                anadir(f, m.group(0), idx.articulo(n_art, ap))
    return aristas


def guardar_aristas(aristas: list[Arista], ruta: Path = REMISIONES_JSON) -> None:
    datos = {
        "politica": POLITICA,
        "aristas": [
            {"origen": a.origen, "frase": a.frase, "destinos": list(a.destinos)} for a in aristas
        ],
    }
    ruta.write_text(
        json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )


def cargar_aristas(ruta: Path = REMISIONES_JSON) -> list[Arista]:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return [Arista(a["origen"], a["frase"], tuple(a["destinos"])) for a in datos["aristas"]]


class Remisiones:
    def __init__(self, aristas: list[Arista], corpus: dict[str, Fragmento]) -> None:
        self._corpus = corpus
        self._salientes: dict[str, list[Arista]] = {}
        self._entrantes: dict[str, list[Arista]] = {}
        for a in aristas:
            self._salientes.setdefault(a.origen, []).append(a)
            for d in a.destinos:
                self._entrantes.setdefault(d, []).append(a)
        # Unidades (artículo/anexo) que cita cada fragmento, sin contar la suya propia.
        self._unidades_citadas = {
            o: {unidad(corpus[d]) for a in lst for d in a.destinos if d in corpus}
            - {unidad(corpus[o])}
            for o, lst in self._salientes.items()
            if o in corpus
        }

    def adelante(self, x: str) -> list[str]:
        """Destinos de un único fragmento que cita X, sin repetir, en orden de aparición."""
        res: list[str] = []
        for a in self._salientes.get(x, []):
            if len(a.destinos) == 1 and a.destinos[0] not in res:
                res.append(a.destinos[0])
        return res[:MAX_ADELANTE_POR_ORIGEN]

    def candidatos_atras(self, x: str) -> list[str]:
        """Remisiones puras a X ordenadas por texto más corto; el primero es el elegido."""
        if x not in self._corpus:
            return []
        u = unidad(self._corpus[x])
        fuentes = {
            a.origen
            for a in self._entrantes.get(x, [])
            if a.origen in self._corpus and self._unidades_citadas.get(a.origen) == {u}
        }
        return sorted(fuentes, key=lambda s: (len(self._corpus[s].texto), s))


def informe_atras(rem: Remisiones, ids: list[str]) -> list[str]:
    """Líneas markdown con los candidatos hacia atrás de cada id (el elegido, en negrita)."""
    lineas = []
    for x in ids:
        cands = rem.candidatos_atras(x)
        detalle = ", ".join(f"**{c}**" if i == 0 else c for i, c in enumerate(cands))
        lineas.append(f"- `{x}`: {detalle or 'sin candidatos'}")
    return lineas
