"""Los tests que no son de integración no dependen del .env ni del entorno local.

Se sustituye `settings` por una configuración sin credenciales y con los valores por
defecto (sin leer .env), de modo que en local se comporten igual que en el CI. Los
`test_integracion_*` siguen usando la configuración real (.env).
"""

import os

import pytest

from app.config import Settings, settings


@pytest.fixture(autouse=True)
def configuracion_aislada(request, monkeypatch):
    if _es_integracion(request.module.__name__):
        return
    limpia = Settings(_env_file=None)
    for nombre in Settings.model_fields:
        monkeypatch.setattr(settings, nombre, getattr(limpia, nombre))


def _es_integracion(nombre_modulo: str) -> bool:
    return nombre_modulo.rsplit(".", 1)[-1].startswith("test_integracion_")


def pytest_collection_modifyitems(config, items):
    """Los `test_integracion_*` llevan el marcador `integracion` y son opt-in: sin
    RUN_INTEGRATION=1 se saltan, exista o no el .env (la comprobación de credenciales de cada
    módulo se aplica además)."""
    activo = os.environ.get("RUN_INTEGRATION") == "1"
    salto = pytest.mark.skip(
        reason="integración: lanza con RUN_INTEGRATION=1 uv run pytest -m integracion"
    )
    for item in items:
        if _es_integracion(item.module.__name__):
            item.add_marker(pytest.mark.integracion)
            if not activo:
                item.add_marker(salto)
