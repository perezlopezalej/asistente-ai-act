import pytest

from app.config import settings
from app.llm import FakeLLM
from app.rag.factory import crear_pipeline
from app.rag.pipeline import Pipeline


def test_sin_credenciales_falla_con_mensaje_claro(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_account_id", None)
    monkeypatch.setattr(settings, "cloudflare_api_token", None)
    monkeypatch.setattr(settings, "database_url", None)
    with pytest.raises(RuntimeError, match="Cloudflare"):
        crear_pipeline()


def test_sin_base_de_datos_falla_con_mensaje_claro(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_account_id", "cuenta")
    monkeypatch.setattr(settings, "cloudflare_api_token", "token")
    monkeypatch.setattr(settings, "database_url", None)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        crear_pipeline()


def test_construye_el_pipeline_real_sin_red(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_account_id", "cuenta")
    monkeypatch.setattr(settings, "cloudflare_api_token", "token")
    monkeypatch.setattr(settings, "database_url", "postgresql://x")
    p = crear_pipeline()
    assert isinstance(p, Pipeline)
    assert p._llm.model == settings.llm_model
    assert p._reescritor is None  # reescritura apagada por defecto


def test_acepta_un_llm_envuelto(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_account_id", "cuenta")
    monkeypatch.setattr(settings, "cloudflare_api_token", "token")
    monkeypatch.setattr(settings, "database_url", "postgresql://x")
    llm = FakeLLM(["x"])
    assert crear_pipeline(llm)._llm is llm
