"""Cadastro e exportacao de apolices climaticas simuladas."""

import csv
import json
import os
import secrets
import sqlite3
import tempfile
from contextlib import closing
from math import isfinite
from pathlib import Path
from uuid import uuid4

from src.dataset import ROOT
from src.indicadores import culturas
from src.municipios import _nome_normalizado, abrir_base, preparar_cadastro

CARTEIRA_ORIGINAL = ROOT / "carteira.csv"
CAMPOS = (
    "apolice",
    "municipio",
    "uf",
    "latitude",
    "longitude",
    "cultura",
    "precipitacao_minima_mm",
    "temperatura_maxima_c",
    "valor_segurado",
)


def _criar_tabela(connection: sqlite3.Connection) -> None:
    connection.execute(
        """CREATE TABLE IF NOT EXISTS seguros_simulados (
            apolice TEXT PRIMARY KEY, codigo_ibge INTEGER NOT NULL,
            municipio TEXT NOT NULL, uf TEXT NOT NULL, latitude REAL NOT NULL,
            longitude REAL NOT NULL, cultura TEXT NOT NULL,
            precipitacao_minima_mm REAL NOT NULL, temperatura_maxima_c REAL NOT NULL,
            valor_segurado REAL NOT NULL, registro_original TEXT,
            UNIQUE(codigo_ibge, cultura)
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS carteira_migracao (
            id INTEGER PRIMARY KEY CHECK(id = 1)
        )"""
    )


def preparar_esquema(database: Path) -> None:
    """Cria tabelas de seguro sem importar ou modificar a carteira original.

    Args:
        database: Base SQLite existente.
    """
    preparar_cadastro(database)
    with closing(abrir_base(database)) as connection, connection:
        _criar_tabela(connection)


def _exportar(connection: sqlite3.Connection, destino: Path) -> None:
    rows = connection.execute(
        """SELECT apolice, municipio, uf, latitude, longitude, cultura,
                  precipitacao_minima_mm, temperatura_maxima_c, valor_segurado
           FROM seguros_simulados ORDER BY apolice"""
    ).fetchall()
    destino.parent.mkdir(parents=True, exist_ok=True)
    nome = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=destino.parent, delete=False
        ) as arquivo:
            nome = arquivo.name
            writer = csv.writer(arquivo)
            writer.writerow(CAMPOS)
            writer.writerows(rows)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(nome, destino)
        nome = None
    finally:
        if nome is not None:
            Path(nome).unlink(missing_ok=True)


def _sincronizar_csv(database: Path) -> None:
    try:
        with closing(abrir_base(database)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            _exportar(connection, database.parent / "carteira.csv")
    except OSError as exc:
        raise OSError(
            "Os dados podem ter sido salvos, mas a exportacao da carteira falhou; tente novamente."
        ) from exc


def preparar_carteira(database: Path, original: Path = CARTEIRA_ORIGINAL) -> None:
    """Migra uma vez a carteira original e exporta a carteira simulada.

    Args:
        database: Base SQLite existente, tambem usada para localizar municipios.
        original: Carteira original preservada sem alteracoes.

    Raises:
        ValueError: Se a carteira original for invalida ou tiver ambiguidades.
        OSError: Se nao for possivel ler ou exportar a carteira.
    """
    preparar_cadastro(database)
    with closing(abrir_base(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        _criar_tabela(connection)
        if not connection.execute(
            "SELECT 1 FROM carteira_migracao WHERE id=1"
        ).fetchone():
            municipios = {}
            for row in connection.execute(
                "SELECT codigo_ibge, nome, uf FROM municipios_referencia"
            ):
                chave = (row["uf"], _nome_normalizado(row["nome"]))
                municipios.setdefault(chave, []).append(row["codigo_ibge"])
            with original.open(encoding="utf-8-sig", newline="") as arquivo:
                reader = csv.DictReader(arquivo)
                required = {
                    "apolice",
                    "municipio",
                    "uf",
                    "latitude",
                    "longitude",
                    "cultura",
                    "valor_segurado",
                }
                if not reader.fieldnames or not required.issubset(reader.fieldnames):
                    raise ValueError("Carteira original sem colunas obrigatorias.")
                for numero, row in enumerate(reader, 2):
                    nome = row["municipio"].strip()
                    uf = row["uf"].strip().upper()
                    codigos = municipios.get((uf, _nome_normalizado(nome)), [])
                    if len(codigos) != 1:
                        raise ValueError(
                            f"Municipio ambiguo na carteira, linha {numero}."
                        )
                    try:
                        latitude = float(row["latitude"])
                        longitude = float(row["longitude"])
                        valor = float(row["valor_segurado"])
                        if not (
                            row["apolice"].strip()
                            and row["cultura"].strip()
                            and isfinite(latitude)
                            and -90 <= latitude <= 90
                            and isfinite(longitude)
                            and -180 <= longitude <= 180
                            and isfinite(valor)
                            and valor >= 0
                        ):
                            raise ValueError("Campos invalidos.")
                        connection.execute(
                            """INSERT INTO seguros_simulados VALUES
                               (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (
                                row["apolice"].strip(),
                                codigos[0],
                                nome,
                                uf,
                                latitude,
                                longitude,
                                row["cultura"].strip(),
                                secrets.randbelow(6) + 5,
                                secrets.randbelow(16) + 30,
                                valor,
                                json.dumps(row, ensure_ascii=False),
                            ),
                        )
                    except (TypeError, ValueError, sqlite3.IntegrityError) as exc:
                        raise ValueError(
                            f"Apolice invalida ou duplicada na linha {numero}."
                        ) from exc
            connection.execute("INSERT INTO carteira_migracao VALUES (1)")
    _sincronizar_csv(database)


def registrar_seguro(
    codigo: int,
    uf: str,
    cultura: str,
    latitude: float,
    longitude: float,
    database: Path,
) -> None:
    """Cadastra municipio e uma apolice simulada por cultura, sem duplicar.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: UF do municipio.
        cultura: Cultura disponivel nas estatisticas estaduais do IBGE.
        latitude: Latitude municipal.
        longitude: Longitude municipal.
        database: Base SQLite que armazena cadastro e apolices.

    Raises:
        ValueError: Se municipio, cultura ou coordenadas forem invalidos.
        OSError: Se a exportacao da carteira falhar.
    """
    if cultura not in culturas(uf, database):
        raise ValueError("Cultura indisponivel para esta UF.")
    if not (
        isfinite(latitude)
        and isfinite(longitude)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        raise ValueError("Coordenadas invalidas.")
    with closing(abrir_base(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        _criar_tabela(connection)
        cidade = connection.execute(
            "SELECT nome FROM municipios_referencia WHERE codigo_ibge=? AND uf=?",
            (codigo, uf),
        ).fetchone()
        if cidade is None:
            raise ValueError("Municipio inexistente na UF.")
        connection.execute(
            """INSERT INTO cadastro_municipios (codigo_ibge, latitude, longitude)
               VALUES (?, ?, ?)
               ON CONFLICT(codigo_ibge) DO UPDATE SET latitude=excluded.latitude,
               longitude=excluded.longitude, atualizado_em=CURRENT_TIMESTAMP""",
            (codigo, latitude, longitude),
        )
        connection.execute(
            """INSERT OR IGNORE INTO seguros_simulados VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)""",
            (
                uuid4().hex,
                codigo,
                cidade["nome"],
                uf,
                latitude,
                longitude,
                cultura,
                secrets.randbelow(6) + 5,
                secrets.randbelow(16) + 30,
                secrets.randbelow(3001) + 2000,
            ),
        )
        connection.execute(
            "UPDATE seguros_simulados SET latitude=?, longitude=? WHERE codigo_ibge=?",
            (latitude, longitude, codigo),
        )
    _sincronizar_csv(database)


def seguros(database: Path, codigo: int) -> list[dict]:
    """Lista apolices simuladas do municipio selecionado.

    Args:
        database: Base SQLite.
        codigo: Codigo IBGE municipal.

    Returns:
        Registros de seguro com cultura, limites e valor.
    """
    with closing(abrir_base(database)) as connection:
        return [
            dict(row)
            for row in connection.execute(
                """SELECT cultura, precipitacao_minima_mm, temperatura_maxima_c, valor_segurado
                   FROM seguros_simulados WHERE codigo_ibge=? ORDER BY cultura""",
                (codigo,),
            )
        ]
