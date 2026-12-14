"""Testes de cadastro municipal e referencias estatisticas."""

import sqlite3
from contextlib import closing
from datetime import date

import pytest
import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import Polygon

from src.dataset import create_schema, rebuild_database
from src.indicadores import culturas, produtividade, referencia_estadual
from src.municipios import (
    MUNICIPIO_PADRAO,
    _geometria_municipal,
    cadastrar,
    cadastrados,
    catalogo,
    centroide_geobr,
    coordenadas_geobr,
    garantir_municipio_padrao,
    importar_municipios_carteira,
    limite_geobr,
)


@pytest.fixture
def base(tmp_path):
    """Cria uma base pequena com dados estaduais e municipais.

    Args:
        tmp_path: Diretorio temporario do pytest.

    Returns:
        Caminho para a base de testes.
    """
    path = tmp_path / "teste.sqlite"
    with closing(sqlite3.connect(path)) as connection, connection:
        create_schema(connection)
        connection.executemany(
            "INSERT INTO municipios_referencia VALUES (?, ?, ?, 1975, 2024, 'TerraClimate')",
            [(1, "Cidade A", "MG"), (2, "Cidade B", "MG")],
        )
        connection.executemany(
            "INSERT INTO clima_mensal VALUES (?, 2, ?, ?)",
            [(1, 20, 290), (2, 24, 290)],
        )
        connection.executemany(
            "INSERT INTO produtividade_estadual VALUES (?, 'MG', 'Soja', ?, 'kg/ha')",
            [(2023, 3000), (2024, None), (2025, 3200)],
        )
    return path


def test_cadastro_atualiza_sem_criar_cidades_invalidas(base):
    """Cadastra, atualiza e rejeita coordenadas ou municipios invalidos.

    Args:
        base: Base SQLite temporaria.
    """
    assert catalogo("MG", base) == [(1, "Cidade A"), (2, "Cidade B")]
    cadastrar(1, -19.0, -43.0, base)
    cadastrar(1, -20.0, -44.0, base)
    cidade = cadastrados(base)[0]
    assert (cidade.codigo_ibge, cidade.latitude, cidade.longitude) == (1, -20.0, -44.0)
    with pytest.raises(ValueError):
        cadastrar(3, -19, -43, base)
    with pytest.raises(ValueError):
        cadastrar(1, float("nan"), -43, base)
    assert len(cadastrados(base)) == 1


def test_referencia_estadual_e_produtividade(base):
    """Calcula a media estadual e conserva ausencia de produtividade.

    Args:
        base: Base SQLite temporaria.
    """
    ref = referencia_estadual("MG", date(2024, 2, 2), base)
    assert ref["temperatura_c"] == 22
    assert ref["precipitacao_diaria_mm"] == 10
    assert ref["municipios_precipitacao"] == 2
    assert culturas("MG", base) == ["Soja"]
    assert [row["rendimento"] for row in produtividade("MG", "Soja", base)] == [
        3000,
        None,
        3200,
    ]


def test_cadastro_persiste_apos_reimportacao(base, monkeypatch):
    """Preserva o cadastro quando as tabelas analiticas sao reconstruidas.

    Args:
        base: Base SQLite temporaria.
        monkeypatch: Fixture para substituir a leitura dos arquivos.
    """
    cadastrar(1, -19, -43, base)

    def importar_clima(connection, path):
        connection.execute(
            "INSERT INTO municipios_referencia VALUES (1, 'Cidade A', 'MG', 1975, 2024, 'TerraClimate')"
        )
        return 1

    monkeypatch.setattr("src.dataset.import_climate", importar_clima)
    monkeypatch.setattr(
        "src.dataset.productivity_rows",
        lambda path, year: [(year, "MG", "Soja", 3000, "kg/ha")],
    )
    rebuild_database(base)
    assert [(item.codigo_ibge, item.latitude) for item in cadastrados(base)] == [
        (1, -19)
    ]


def test_importa_carteira_sem_sobrescrever_cadastro(base, tmp_path):
    """Deduplica a carteira e preserva coordenadas cadastradas manualmente."""
    carteira = tmp_path / "carteira.csv"
    carteira.write_text(
        "municipio,uf,latitude,longitude\n"
        " cidade a ,mg,-19,-43\n"
        "Cidade A,MG,-19,-43\n"
        "Cidade B,MG,-20,-44\n",
        encoding="utf-8",
    )
    cadastrar(1, -18, -42, base)
    assert importar_municipios_carteira(base, carteira) == 1
    assert importar_municipios_carteira(base, carteira) == 0
    assert [(c.codigo_ibge, c.latitude, c.longitude) for c in cadastrados(base)] == [
        (1, -18, -42),
        (2, -20, -44),
    ]


@pytest.mark.parametrize(
    "linha",
    [
        "Desconhecida,MG,-20,-44",
        "Cidade B,MG,nan,-44",
        "Cidade B,MG,91,-44",
        "Cidade A,MG,-21,-44",
        "Cidade B,MG,invalido,-44",
    ],
)
def test_importacao_invalida_nao_insere_parcialmente(base, tmp_path, linha):
    """Rejeita dados invalidos e conflitos antes de inserir qualquer cidade."""
    carteira = tmp_path / "carteira.csv"
    carteira.write_text(
        f"municipio,uf,latitude,longitude\nCidade A,MG,-19,-43\n{linha}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        importar_municipios_carteira(base, carteira)
    assert cadastrados(base) == []


def test_garante_padrao_sem_atualizar_cadastro_existente(base, monkeypatch):
    """Consulta geobr apenas quando Luiziânia ainda nao esta cadastrada."""
    with closing(sqlite3.connect(base)) as connection, connection:
        connection.execute(
            "INSERT INTO municipios_referencia VALUES (?, 'Luiziânia', 'SP', 1975, 2024, 'TerraClimate')",
            (MUNICIPIO_PADRAO,),
        )
    calls = []

    def coordenadas(codigo, uf):
        calls.append((codigo, uf))
        return -21.6, -50.3

    monkeypatch.setattr("src.municipios.coordenadas_geobr", coordenadas)
    garantir_municipio_padrao(base)
    cadastrar(MUNICIPIO_PADRAO, -21.5, -50.4, base)
    garantir_municipio_padrao(base)
    assert calls == [(MUNICIPIO_PADRAO, "SP")]
    assert cadastrados(base)[0].latitude == -21.5


def test_centroide_usa_geometria_em_projecao_de_area(monkeypatch):
    """Calcula centroide da malha, distinto do ponto representativo interno."""
    x, y = Transformer.from_crs("EPSG:4326", "EPSG:5880", always_xy=True).transform(
        -50, -20
    )
    malha = gpd.GeoDataFrame(
        {"code_muni": [1]},
        geometry=[Polygon([(x, y), (x + 60000, y), (x, y + 30000)])],
        crs="EPSG:5880",
    )
    chamadas = []

    def ler_malha(**kwargs):
        chamadas.append(kwargs)
        return malha

    monkeypatch.setattr("geobr.read_municipality", ler_malha)
    _geometria_municipal.cache_clear()
    centroide_geobr.cache_clear()
    longitude, latitude = Transformer.from_crs(
        "EPSG:5880", "EPSG:4326", always_xy=True
    ).transform(x + 20000, y + 10000)
    assert centroide_geobr(1, "MG") == pytest.approx((latitude, longitude))
    assert centroide_geobr(1, "MG") != pytest.approx(coordenadas_geobr(1, "MG"))
    assert limite_geobr(1, "MG").equals_exact(
        malha.to_crs("EPSG:4326").geometry.iloc[0], tolerance=1e-8
    )
    assert len(chamadas) == 1
    with pytest.raises(ValueError, match="nao encontrado"):
        centroide_geobr(2, "MG")
    centroide_geobr.cache_clear()
    _geometria_municipal.cache_clear()
