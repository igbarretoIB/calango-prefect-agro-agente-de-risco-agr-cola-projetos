"""Testes da persistência operacional compartilhada no SQLite."""

import sqlite3

from src.persistencia import (
    salvar_coleta_sqlite,
    salvar_decisoes_sqlite,
    salvar_relatorio_sqlite,
)


def test_salvar_coleta_e_decisoes_no_sqlite(tmp_path, monkeypatch):
    """Persiste coleta, município, falha e decisão na base compartilhada.

    Args:
        tmp_path: Diretório temporário isolado.
        monkeypatch: Fixture para configurar o caminho do banco.
    """
    database = tmp_path / "calango.sqlite3"
    monkeypatch.setenv("CALANGO_DB", str(database))

    collection = {
        "run_id": "coleta-1",
        "reference_date": "2026-12-19",
        "created_at": "2026-12-19T18:00:00-03:00",
        "total_municipalities": 2,
        "failed_count": 1,
        "municipalities": [
            {
                "municipio": "Luiziânia",
                "temperature_observed_date": "2026-12-19",
                "temperature_openmeteo_c": 30.0,
                "temperature_openweathermap_c": 31.0,
                "temperature_difference_c": 1.0,
                "suspeito": False,
                "rainfall_last_30d_mm": 100.0,
                "rainfall_next_7d_mm": 20.0,
            }
        ],
        "failed_municipalities": [
            {"municipio": "Outra Cidade", "erro": "Fonte indisponível"}
        ],
    }
    salvar_coleta_sqlite(collection)

    result = {
        "run_id": "decisao-1",
        "collection_run_id": "coleta-1",
        "reference_date": "2026-12-19",
        "created_at": "2026-12-19T18:10:00-03:00",
        "decisions": {
            "indemnities": [],
            "alerts": [
                {
                    "apolice": "ap-1",
                    "codigo_ibge": 3527702,
                    "municipio": "Luiziânia",
                    "uf": "SP",
                    "cultura": "Milho",
                    "nivel": "Alerta",
                    "fator": 0.1,
                    "valor_indenizacao": 300.0,
                    "chuva_prevista_7d_mm": 20.0,
                    "motivo": "Simulação baseada nos dados.",
                }
            ],
            "manual_checks": [],
        },
    }
    salvar_decisoes_sqlite(result)

    with sqlite3.connect(database) as connection:
        connection.row_factory = sqlite3.Row
        coleta = connection.execute(
            "SELECT status, failed_count FROM coleta_execucoes"
        ).fetchone()
        clima = connection.execute(
            "SELECT temperature_openmeteo_c FROM clima_observado"
        ).fetchone()
        falha = connection.execute(
            "SELECT municipio FROM coleta_falhas"
        ).fetchone()
        decisao = connection.execute(
            "SELECT tipo_decisao, nivel FROM apolice_decisoes"
        ).fetchone()

    assert coleta["status"] == "Failed"
    assert coleta["failed_count"] == 1
    assert clima["temperature_openmeteo_c"] == 30.0
    assert falha["municipio"] == "Outra Cidade"
    assert decisao["tipo_decisao"] == "alerta"
    assert decisao["nivel"] == "Alerta"


def test_salvar_relatorio_registra_metadados(tmp_path, monkeypatch):
    """Grava o resultado do PDF sem adicionar o conteúdo binário.

    Args:
        tmp_path: Diretório temporário isolado.
        monkeypatch: Fixture para configurar o caminho do banco.
    """
    database = tmp_path / "calango.sqlite3"
    monkeypatch.setenv("CALANGO_DB", str(database))
    snapshot = {
        "contexto": {
            "codigo_ibge": 3527702,
            "municipio": "Luiziânia",
            "uf": "SP",
            "cultura": "Milho",
        }
    }
    salvar_relatorio_sqlite(
        run_id="pdf-1",
        created_at="2026-12-19T19:00:00-03:00",
        status="Completed",
        snapshot=snapshot,
        pdf_bytes=12345,
    )

    with sqlite3.connect(database) as connection:
        row = connection.execute(
            "SELECT status, codigo_ibge, municipio, pdf_bytes "
            "FROM relatorios_gerados WHERE run_id = 'pdf-1'"
        ).fetchone()

    assert row == ("Completed", 3527702, "Luiziânia", 12345)

