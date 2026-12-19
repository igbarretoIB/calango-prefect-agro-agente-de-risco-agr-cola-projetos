"""Persistencia operacional compartilhada pelos flows da plataforma."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def database_path() -> Path:
    """Resolve o arquivo SQLite compartilhado com o painel."""
    return Path(
        os.environ.get("CALANGO_DB")
        or os.environ.get("CARTEIRA_DB")
        or "/app/data/calango.sqlite3"
    )


def abrir_conexao() -> sqlite3.Connection:
    """Abre uma conexão pronta para gravação concorrente."""
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def preparar_tabelas(connection: sqlite3.Connection) -> None:
    """Cria tabelas operacionais sem alterar os dados históricos importados."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS coleta_execucoes (
            run_id TEXT PRIMARY KEY,
            reference_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            total_municipalities INTEGER NOT NULL,
            failed_count INTEGER NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS clima_observado (
            run_id TEXT NOT NULL,
            municipio TEXT NOT NULL,
            reference_date TEXT NOT NULL,
            observed_date TEXT,
            temperature_openmeteo_c REAL,
            temperature_openweathermap_c REAL,
            temperature_difference_c REAL,
            suspeito INTEGER NOT NULL DEFAULT 0,
            rainfall_last_30d_mm REAL,
            rainfall_next_7d_mm REAL,
            PRIMARY KEY (run_id, municipio),
            FOREIGN KEY (run_id) REFERENCES coleta_execucoes(run_id)
        );
        CREATE TABLE IF NOT EXISTS coleta_falhas (
            run_id TEXT NOT NULL,
            municipio TEXT NOT NULL,
            erro TEXT NOT NULL,
            PRIMARY KEY (run_id, municipio),
            FOREIGN KEY (run_id) REFERENCES coleta_execucoes(run_id)
        );
        CREATE TABLE IF NOT EXISTS apolice_decisoes (
            run_id TEXT NOT NULL,
            collection_run_id TEXT,
            reference_date TEXT NOT NULL,
            created_at TEXT NOT NULL,
            apolice TEXT NOT NULL,
            codigo_ibge INTEGER,
            municipio TEXT NOT NULL,
            uf TEXT,
            cultura TEXT,
            tipo_decisao TEXT NOT NULL,
            nivel TEXT,
            fator REAL,
            valor_indenizacao REAL,
            chuva_prevista_7d_mm REAL,
            motivo TEXT NOT NULL,
            PRIMARY KEY (run_id, apolice)
        );
        CREATE TABLE IF NOT EXISTS relatorios_gerados (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            codigo_ibge INTEGER,
            municipio TEXT,
            uf TEXT,
            cultura TEXT,
            pdf_bytes INTEGER,
            erro TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_clima_observado_reference
            ON clima_observado(reference_date);
        CREATE INDEX IF NOT EXISTS idx_apolice_decisoes_reference
            ON apolice_decisoes(reference_date);
        CREATE INDEX IF NOT EXISTS idx_relatorios_created
            ON relatorios_gerados(created_at);
        """
    )


def salvar_coleta_sqlite(collection: dict[str, Any]) -> None:
    """Persiste uma execução e seus municípios, suspeitas e falhas."""
    with closing(abrir_conexao()) as connection, connection:
        preparar_tabelas(connection)
        run_id = str(collection["run_id"])
        failed_count = int(collection["failed_count"])
        total = int(collection["total_municipalities"])
        status = "Failed" if total and failed_count / total > 0.20 else "Completed"
        connection.execute(
            """INSERT OR REPLACE INTO coleta_execucoes
               (run_id, reference_date, created_at, total_municipalities,
                failed_count, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                collection["reference_date"],
                collection["created_at"],
                total,
                failed_count,
                status,
            ),
        )
        connection.execute("DELETE FROM clima_observado WHERE run_id = ?", (run_id,))
        connection.execute("DELETE FROM coleta_falhas WHERE run_id = ?", (run_id,))
        for item in collection["municipalities"]:
            connection.execute(
                """INSERT INTO clima_observado (
                       run_id, municipio, reference_date, observed_date,
                       temperature_openmeteo_c, temperature_openweathermap_c,
                       temperature_difference_c, suspeito,
                       rainfall_last_30d_mm, rainfall_next_7d_mm
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run_id,
                    item["municipio"],
                    collection["reference_date"],
                    item.get("temperature_observed_date"),
                    item.get("temperature_openmeteo_c"),
                    item.get("temperature_openweathermap_c"),
                    item.get("temperature_difference_c"),
                    1 if item.get("suspeito") else 0,
                    item.get("rainfall_last_30d_mm"),
                    item.get("rainfall_next_7d_mm"),
                ),
            )
        for item in collection["failed_municipalities"]:
            connection.execute(
                """INSERT INTO coleta_falhas (run_id, municipio, erro)
                   VALUES (?, ?, ?)""",
                (run_id, item["municipio"], item["erro"]),
            )


def salvar_decisoes_sqlite(result: dict[str, Any]) -> None:
    """Persiste indenizações, alertas e casos de revisão manual."""
    decisions = result["decisions"]
    with closing(abrir_conexao()) as connection, connection:
        preparar_tabelas(connection)
        run_id = str(result["run_id"])
        connection.execute("DELETE FROM apolice_decisoes WHERE run_id = ?", (run_id,))
        registros = (
            ("indenizacao", decisions["indemnities"]),
            ("alerta", decisions["alerts"]),
            ("conferencia_manual", decisions["manual_checks"]),
        )
        for tipo, items in registros:
            for item in items:
                connection.execute(
                    """INSERT OR REPLACE INTO apolice_decisoes (
                           run_id, collection_run_id, reference_date, created_at,
                           apolice, codigo_ibge, municipio, uf, cultura,
                           tipo_decisao, nivel, fator, valor_indenizacao,
                           chuva_prevista_7d_mm, motivo
                       ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        run_id,
                        result.get("collection_run_id"),
                        result["reference_date"],
                        result["created_at"],
                        str(item.get("apolice", "")),
                        item.get("codigo_ibge"),
                        str(item.get("municipio", "")),
                        item.get("uf"),
                        item.get("cultura"),
                        tipo,
                        item.get("nivel"),
                        item.get("fator"),
                        item.get("valor_indenizacao"),
                        item.get("chuva_prevista_7d_mm"),
                        item.get("motivo", ""),
                    ),
                )


def salvar_relatorio_sqlite(
    run_id: str,
    created_at: str,
    status: str,
    snapshot: dict[str, Any] | None = None,
    pdf_bytes: int | None = None,
    erro: str | None = None,
) -> None:
    """Registra metadados do relatório sem persistir o PDF binário."""
    context = (snapshot or {}).get("contexto", {})
    with closing(abrir_conexao()) as connection, connection:
        preparar_tabelas(connection)
        connection.execute(
            """INSERT OR REPLACE INTO relatorios_gerados (
                   run_id, created_at, status, codigo_ibge, municipio, uf,
                   cultura, pdf_bytes, erro
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                run_id,
                created_at,
                status,
                context.get("codigo_ibge"),
                context.get("municipio"),
                context.get("uf"),
                context.get("cultura"),
                pdf_bytes,
                erro,
            ),
        )
