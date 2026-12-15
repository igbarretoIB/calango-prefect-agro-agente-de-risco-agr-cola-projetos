"""Testes de carteira simulada e classificacao de risco."""

import csv
import sqlite3
from contextlib import closing

import pytest

from src.carteira import preparar_carteira, registrar_seguro, seguros
from src.dataset import create_schema
from src.risco import classificar_precipitacao, classificar_temperatura, combinar_riscos
from flows.logic import load_policies_database


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [(27, "Normal"), (27.01, "Alerta"), (35, "Alerta"), (35.01, "Crítico")],
)
def test_temperatura_nos_limites(valor, esperado):
    """Classifica inclusive os extremos escolhidos."""
    assert classificar_temperatura(valor, 35) == esperado


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [(7.99, "Crítico"), (8, "Alerta"), (15, "Alerta"), (15.01, "Normal")],
)
def test_chuva_nos_limites(valor, esperado):
    """Classifica chuva diaria ou semanal sem lacunas."""
    assert classificar_precipitacao(valor, 8) == esperado


def test_pior_risco_e_dados_invalidos():
    """Usa o pior fator e rejeita dados meteorologicos nao finitos."""
    assert combinar_riscos("Alerta", "Crítico") == ("Crítico", 0.2)
    with pytest.raises(ValueError):
        classificar_temperatura(float("nan"), 35)
    with pytest.raises(ValueError):
        classificar_precipitacao(-1, 8)


def test_migracao_e_cadastro_por_cultura(tmp_path):
    """Mantem original e cria uma apolice estavel para cada cultura."""
    database = tmp_path / "base.sqlite"
    original = tmp_path / "original.csv"
    original.write_text(
        "apolice,municipio,uf,latitude,longitude,cultura,limite_chuva_mm,valor_segurado,fator\n"
        "P1,Cidade,SP,-20,-50,Milho,100,3000,0.2\n",
        encoding="utf-8",
    )
    with closing(sqlite3.connect(database)) as connection, connection:
        create_schema(connection)
        connection.execute(
            "INSERT INTO municipios_referencia VALUES (1, 'Cidade', 'SP', 1975, 2024, 'TerraClimate')"
        )
        for cultura in ("Soja", "Cana"):
            connection.execute(
                "INSERT INTO produtividade_estadual VALUES (2024, 'SP', ?, 1000, 'kg/ha')",
                (cultura,),
            )
    conteudo_original = original.read_bytes()
    preparar_carteira(database, original)
    registrar_seguro(1, "SP", "Soja", -20, -50, database)
    primeira = seguros(database, 1)
    registrar_seguro(1, "SP", "Soja", -20, -50, database)
    assert seguros(database, 1) == primeira
    registrar_seguro(1, "SP", "Cana", -20, -50, database)
    registros = seguros(database, 1)
    assert len(registros) == 3
    for registro in registros:
        assert 5 <= registro["precipitacao_minima_mm"] <= 10
        assert 30 <= registro["temperatura_maxima_c"] <= 45
        assert 2000 <= registro["valor_segurado"] <= 5000
    assert original.read_bytes() == conteudo_original
    with (tmp_path / "carteira.csv").open(encoding="utf-8", newline="") as arquivo:
        assert len(list(csv.DictReader(arquivo))) == 3
    assert len(load_policies_database(database)) == 3


def test_falha_na_exportacao_nao_duplica_ao_repetir(tmp_path, monkeypatch):
    """Falha na exportacao informa erro e uma tentativa posterior e idempotente."""
    database = tmp_path / "base.sqlite"
    with closing(sqlite3.connect(database)) as connection, connection:
        create_schema(connection)
        connection.execute(
            "INSERT INTO municipios_referencia VALUES (1, 'Cidade', 'SP', 1975, 2024, 'TerraClimate')"
        )
        connection.execute(
            "INSERT INTO produtividade_estadual VALUES (2024, 'SP', 'Soja', 1000, 'kg/ha')"
        )
    from src.carteira import preparar_esquema

    preparar_esquema(database)
    with monkeypatch.context() as patch:

        def falhar(*args):
            raise OSError("erro simulado")

        patch.setattr("src.carteira._exportar", falhar)
        with pytest.raises(OSError, match="podem ter sido salvos"):
            registrar_seguro(1, "SP", "Soja", -20, -50, database)
    anterior = seguros(database, 1)
    registrar_seguro(1, "SP", "Soja", -20, -50, database)
    assert seguros(database, 1) == anterior
    assert len(load_policies_database(database)) == 1
