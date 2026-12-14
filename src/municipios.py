"""Cadastro local de municipios e consulta a coordenadas do geobr."""

import csv
import sqlite3
import unicodedata
from contextlib import closing
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon

from src.dataset import ROOT

DATABASE = ROOT / "data" / "calango.sqlite3"
MUNICIPIO_PADRAO = 3527702
UF_PADRAO = "SP"


@dataclass(frozen=True)
class Municipio:
    """Representa um municipio cadastrado com sua coordenada de referencia."""

    codigo_ibge: int
    nome: str
    uf: str
    latitude: float
    longitude: float


def abrir_base(path: Path = DATABASE) -> sqlite3.Connection:
    """Abre a base existente sem criar um arquivo vazio por engano.

    Args:
        path: Caminho da base analitica.

    Returns:
        Conexao SQLite com linhas nomeadas.

    Raises:
        FileNotFoundError: Se a importacao inicial ainda nao foi executada.
    """
    if not path.is_file():
        raise FileNotFoundError(
            "Base nao encontrada. Execute 'uv run task dataset' na raiz do projeto."
        )
    connection = sqlite3.connect(path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def preparar_cadastro(path: Path = DATABASE) -> None:
    """Cria a tabela de cadastro independente das tabelas reimportadas.

    Args:
        path: Caminho da base analitica.
    """
    with closing(abrir_base(path)) as connection, connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS cadastro_municipios (
                codigo_ibge INTEGER PRIMARY KEY,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                atualizado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )


def catalogo(uf: str, path: Path = DATABASE) -> list[tuple[int, str]]:
    """Lista municipios da fonte historica para uma UF.

    Args:
        uf: Sigla da unidade federativa.
        path: Caminho da base.

    Returns:
        Pares de codigo IBGE e nome municipal.
    """
    with closing(abrir_base(path)) as connection:
        rows = connection.execute(
            "SELECT codigo_ibge, nome FROM municipios_referencia WHERE uf = ? ORDER BY nome",
            (uf,),
        ).fetchall()
    return [(row["codigo_ibge"], row["nome"]) for row in rows]


def _nome_normalizado(nome: str) -> str:
    normalized = unicodedata.normalize("NFKD", " ".join(nome.casefold().split()))
    return "".join(char for char in normalized if not unicodedata.combining(char))


def importar_municipios_carteira(
    path: Path = DATABASE, carteira: Path = ROOT / "carteira.csv"
) -> int:
    """Registra municipios da carteira sem sobrescrever cadastros existentes.

    Args:
        path: Caminho da base analitica.
        carteira: CSV com municipio, UF e coordenadas.

    Returns:
        Quantidade de municipios novos inseridos.

    Raises:
        ValueError: Se houver linhas invalidas, conflitos ou cidades sem correspondencia.
    """
    preparar_cadastro(path)
    with closing(abrir_base(path)) as connection, connection:
        municipios: dict[tuple[str, str], list[int]] = {}
        for row in connection.execute(
            "SELECT codigo_ibge, nome, uf FROM municipios_referencia"
        ):
            key = (row["uf"], _nome_normalizado(row["nome"]))
            municipios.setdefault(key, []).append(row["codigo_ibge"])

        coords: dict[int, tuple[float, float]] = {}
        with carteira.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            required = {"municipio", "uf", "latitude", "longitude"}
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise ValueError(
                    "A carteira nao possui as colunas municipais obrigatorias."
                )
            for line, row in enumerate(reader, 2):
                try:
                    name = row["municipio"].strip()
                    uf = row["uf"].strip().upper()
                    latitude = float(row["latitude"])
                    longitude = float(row["longitude"])
                except (AttributeError, TypeError, ValueError) as exc:
                    raise ValueError(
                        f"Dados municipais invalidos na linha {line}."
                    ) from exc
                if not name or not (
                    isfinite(latitude)
                    and isfinite(longitude)
                    and -90 <= latitude <= 90
                    and -180 <= longitude <= 180
                ):
                    raise ValueError(f"Dados municipais invalidos na linha {line}.")
                matches = municipios.get((uf, _nome_normalizado(name)), [])
                if len(matches) != 1:
                    raise ValueError(
                        f"Municipio sem correspondencia unica na linha {line}."
                    )
                codigo = matches[0]
                coordinate = (latitude, longitude)
                if codigo in coords and coords[codigo] != coordinate:
                    raise ValueError(f"Coordenadas divergentes na linha {line}.")
                coords[codigo] = coordinate
        if not coords:
            raise ValueError("A carteira nao contem municipios.")
        before = connection.total_changes
        connection.executemany(
            """INSERT OR IGNORE INTO cadastro_municipios
               (codigo_ibge, latitude, longitude) VALUES (?, ?, ?)""",
            [(codigo, lat, lon) for codigo, (lat, lon) in coords.items()],
        )
        return connection.total_changes - before


def garantir_municipio_padrao(path: Path = DATABASE) -> None:
    """Cadastra Luiziânia/SP se ainda nao estiver no cadastro.

    Args:
        path: Caminho da base analitica.

    Raises:
        ValueError: Se a cidade nao constar do catalogo climatico.
    """
    preparar_cadastro(path)
    with closing(abrir_base(path)) as connection:
        registered = connection.execute(
            "SELECT 1 FROM cadastro_municipios WHERE codigo_ibge = ?",
            (MUNICIPIO_PADRAO,),
        ).fetchone()
        exists = connection.execute(
            "SELECT 1 FROM municipios_referencia WHERE codigo_ibge = ? AND uf = ?",
            (MUNICIPIO_PADRAO, UF_PADRAO),
        ).fetchone()
    if not exists:
        raise ValueError("Luiziânia/SP nao consta do catalogo climatico.")
    if not registered:
        latitude, longitude = coordenadas_geobr(MUNICIPIO_PADRAO, UF_PADRAO)
        cadastrar(MUNICIPIO_PADRAO, latitude, longitude, path)


@lru_cache(maxsize=256)
def _geometria_municipal(codigo: int, uf: str):
    import geobr

    geometria = geobr.read_municipality(code_muni=uf, year=2020, simplified=True)
    cidade = geometria.loc[geometria["code_muni"].astype(int) == codigo]
    if (
        len(cidade) != 1
        or cidade.geometry.is_empty.any()
        or cidade.geometry.isna().any()
    ):
        raise ValueError(f"Municipio {codigo} nao encontrado na malha geobr de 2020.")
    return cidade.to_crs("EPSG:5880").geometry


def coordenadas_geobr(codigo: int, uf: str) -> tuple[float, float]:
    """Obtem um ponto representativo dentro da malha municipal do geobr.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: Sigla da UF para selecionar a malha.

    Returns:
        Latitude e longitude do ponto representativo em WGS84.

    Raises:
        ValueError: Se a malha nao contiver o municipio ou sua geometria.
    """
    ponto = (
        _geometria_municipal(codigo, uf)
        .representative_point()
        .to_crs("EPSG:4326")
        .iloc[0]
    )
    return float(ponto.y), float(ponto.x)


@lru_cache(maxsize=256)
def centroide_geobr(codigo: int, uf: str) -> tuple[float, float]:
    """Calcula o centroide da malha municipal projetada em area.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: Sigla da UF para selecionar a malha.

    Returns:
        Latitude e longitude do centroide em WGS84.

    Raises:
        ValueError: Se a malha nao contiver o municipio ou sua geometria.
    """
    ponto = _geometria_municipal(codigo, uf).centroid.to_crs("EPSG:4326").iloc[0]
    if not (isfinite(ponto.y) and isfinite(ponto.x)):
        raise ValueError(f"Centroide invalido na malha geobr do municipio {codigo}.")
    return float(ponto.y), float(ponto.x)


def limite_geobr(codigo: int, uf: str) -> Polygon | MultiPolygon:
    """Obtem os limites municipais simplificados do geobr em WGS84.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: Sigla da UF para selecionar a malha.

    Returns:
        Geometria municipal, incluindo eventuais ilhas e recortes internos.

    Raises:
        ValueError: Se a malha nao contiver um poligono municipal valido.
    """
    geometria = _geometria_municipal(codigo, uf).to_crs("EPSG:4326").iloc[0]
    if not isinstance(geometria, (Polygon, MultiPolygon)) or geometria.is_empty:
        raise ValueError(f"Limite invalido na malha geobr do municipio {codigo}.")
    return geometria


def cadastrar(
    codigo: int, latitude: float, longitude: float, path: Path = DATABASE
) -> None:
    """Cadastra ou atualiza um municipio existente no catalogo.

    Args:
        codigo: Codigo IBGE da cidade.
        latitude: Latitude em graus.
        longitude: Longitude em graus.
        path: Caminho da base.

    Raises:
        ValueError: Se a cidade ou as coordenadas forem invalidas.
    """
    if not (isfinite(latitude) and isfinite(longitude)) or not (
        -90 <= latitude <= 90 and -180 <= longitude <= 180
    ):
        raise ValueError("Coordenadas invalidas.")
    preparar_cadastro(path)
    with closing(abrir_base(path)) as connection, connection:
        exists = connection.execute(
            "SELECT 1 FROM municipios_referencia WHERE codigo_ibge = ?", (codigo,)
        ).fetchone()
        if not exists:
            raise ValueError("Municipio inexistente no catalogo climatico.")
        connection.execute(
            """INSERT INTO cadastro_municipios (codigo_ibge, latitude, longitude)
               VALUES (?, ?, ?)
               ON CONFLICT(codigo_ibge) DO UPDATE SET latitude=excluded.latitude,
               longitude=excluded.longitude, atualizado_em=CURRENT_TIMESTAMP""",
            (codigo, latitude, longitude),
        )


def cadastrados(path: Path = DATABASE) -> list[Municipio]:
    """Lista os municipios cadastrados e suas coordenadas.

    Args:
        path: Caminho da base.

    Returns:
        Municipios disponiveis para os filtros do painel.
    """
    preparar_cadastro(path)
    with closing(abrir_base(path)) as connection:
        rows = connection.execute(
            """SELECT r.codigo_ibge, r.nome, r.uf, c.latitude, c.longitude
               FROM cadastro_municipios c
               JOIN municipios_referencia r ON r.codigo_ibge = c.codigo_ibge
               ORDER BY r.uf, r.nome"""
        ).fetchall()
    return [Municipio(*row) for row in rows]
