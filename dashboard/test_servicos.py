"""Testes de preparacao dos indicadores do painel."""

from pathlib import Path

import pytest

from dashboard.servicos import desvio, montar_contexto
from src.municipios import Municipio


def test_contexto_nao_apresenta_media_como_previsao(monkeypatch):
    """Calcula a media apenas sobre anos positivos e preserva lacunas.

    Args:
        monkeypatch: Fixture para substituir consultas da base.
    """
    monkeypatch.setattr(
        "dashboard.servicos.referencia_estadual",
        lambda uf, dia, database: {"temperatura_c": 25, "precipitacao_diaria_mm": 4},
    )
    yields = [
        {"ano": 2023, "rendimento": 3000, "unidade": "kg/ha"},
        {"ano": 2024, "rendimento": 0, "unidade": "kg/ha"},
        {"ano": 2025, "rendimento": None, "unidade": "kg/ha"},
    ]
    monkeypatch.setattr("dashboard.servicos.produtividade", lambda *args: yields)
    cidade = Municipio(1, "Cidade", "MG", -19, -43)
    clima = {"daily_history": [{"date": "2024-02-01", "precipitation_mm": 1}]}
    context = montar_contexto(cidade, "Soja", clima, Path("base.sqlite"))
    assert context["produtividade_media_estadual"] == 3000
    assert context["produtividade_anos_validos"] == 1
    assert "nao e previsao" in context["metodologia"]
    assert context["produtividade_anual"] == yields


def test_comparacoes_e_historico_ausente():
    """Diferencia ausencia, valor acima e ausencia de dias historicos."""
    assert "insuficientes" in desvio(None, 1, "mm")
    assert "acima" in desvio(2, 1, "mm")
    assert "abaixo" in desvio(0, 1, "mm")
    with pytest.raises(ValueError):
        montar_contexto(
            Municipio(1, "Cidade", "MG", -19, -43),
            "Soja",
            {"daily_history": []},
            Path("base.sqlite"),
        )
