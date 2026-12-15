"""Fluxo Prefect para cadastro municipal e seguros climaticos simulados."""

import os
from pathlib import Path

from prefect import flow, task
from prefect.cache_policies import NO_CACHE
from prefect.settings import PREFECT_API_URL, temporary_settings

from src.carteira import registrar_seguro
from src.municipios import cadastrados, coordenadas_geobr


@task(name="registrar-cidade-e-seguro", persist_result=False, cache_policy=NO_CACHE)
def registrar_cidade(codigo: int, uf: str, cultura: str, database: str) -> None:
    """Registra municipio e seguro simulado na base local.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: UF escolhida.
        cultura: Cultura do IBGE escolhida.
        database: Caminho da base SQLite.
    """
    existente = next(
        (
            cidade
            for cidade in cadastrados(Path(database))
            if cidade.codigo_ibge == codigo
        ),
        None,
    )
    if existente is not None:
        latitude, longitude = existente.latitude, existente.longitude
    else:
        latitude, longitude = coordenadas_geobr(codigo, uf)
    registrar_seguro(codigo, uf, cultura, latitude, longitude, Path(database))


@flow(name="cadastrar-cidade-e-seguro", persist_result=False)
def fluxo_cadastro(codigo: int, uf: str, cultura: str, database: str) -> None:
    """Orquestra o registro municipal e sua apolice simulada.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: UF escolhida.
        cultura: Cultura do IBGE escolhida.
        database: Caminho da base SQLite.
    """
    registrar_cidade(codigo, uf, cultura, database)


def executar_cadastro(codigo: int, uf: str, cultura: str, database: Path) -> None:
    """Executa o cadastro no Prefect configurado.

    Args:
        codigo: Codigo IBGE do municipio.
        uf: UF escolhida.
        cultura: Cultura do IBGE escolhida.
        database: Caminho da base SQLite.

    Raises:
        RuntimeError: Se a API Prefect nao estiver configurada.
    """
    api_url = os.environ.get("PREFECT_API_URL")
    if not api_url:
        raise RuntimeError("Configure PREFECT_API_URL para cadastrar a apólice.")
    with temporary_settings({PREFECT_API_URL: api_url}):
        fluxo_cadastro(codigo, uf, cultura, str(database))
