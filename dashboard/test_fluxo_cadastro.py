"""Testes do fluxo de cadastro de cidade e cultura."""

import pytest

from dashboard.fluxo_cadastro import (
    acionar_coleta_pos_cadastro,
    executar_cadastro,
    fluxo_cadastro,
)


def test_fluxo_encadeia_cadastro(monkeypatch, tmp_path):
    """Encaminha a selecao sem criar servidor nem consultar rede."""
    chamadas = []
    acionar = []
    monkeypatch.setattr(
        "dashboard.fluxo_cadastro.registrar_cidade",
        lambda *args: chamadas.append(args),
    )
    monkeypatch.setattr(
        "dashboard.fluxo_cadastro.acionar_coleta_pos_cadastro",
        lambda *args: acionar.append(args),
    )
    fluxo_cadastro.fn(1, "SP", "Soja", str(tmp_path / "base.sqlite"))
    assert chamadas == [(1, "SP", "Soja", str(tmp_path / "base.sqlite"))]
    assert acionar == [(str(tmp_path / "base.sqlite"),)]


def test_fluxo_exige_prefect_configurado(monkeypatch, tmp_path):
    """Recusa cadastro sem a configuracao explicita do servidor Prefect."""
    monkeypatch.delenv("PREFECT_API_URL", raising=False)
    with pytest.raises(RuntimeError, match="PREFECT_API_URL"):
        executar_cadastro(1, "SP", "Soja", tmp_path / "base.sqlite")


def test_fluxo_respeita_url_configurada_apos_import(monkeypatch, tmp_path):
    """Usa a URL carregada do ambiente mesmo depois do import do Prefect."""
    from prefect.settings import get_current_settings

    monkeypatch.setenv("PREFECT_API_URL", "http://127.0.0.1:4200/api")
    urls = []
    monkeypatch.setattr(
        "dashboard.fluxo_cadastro.fluxo_cadastro",
        lambda *args: urls.append(get_current_settings().api.url),
    )
    executar_cadastro(1, "SP", "Soja", tmp_path / "base.sqlite")
    assert urls == ["http://127.0.0.1:4200/api"]


def test_task_aciona_coleta_pos_cadastro(monkeypatch, tmp_path):
    """Executa a coleta imediatamente após o cadastro."""
    chamadas = []

    class Estado:
        def __str__(self):
            return "Completed"

        def is_completed(self):
            return True

    class FluxoExecutado:
        state = Estado()

    def executar(name, **kwargs):
        chamadas.append((name, kwargs))
        return FluxoExecutado()

    monkeypatch.setattr(
        "dashboard.fluxo_cadastro.run_deployment",
        executar,
    )
    resultado = acionar_coleta_pos_cadastro.fn(str(tmp_path / "base.sqlite"))

    assert len(chamadas) == 1
    assert chamadas[0][0].startswith("coletar-dados-climaticos/")
    assert resultado["coleta"] == "Completed"
