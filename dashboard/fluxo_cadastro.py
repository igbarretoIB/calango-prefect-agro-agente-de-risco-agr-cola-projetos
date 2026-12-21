"""Fluxo Prefect para cadastro municipal e seguros climaticos simulados."""

import os
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from prefect import flow, task
from prefect.cache_policies import NO_CACHE
from prefect.deployments import run_deployment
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


@task(
    name="acionar-coleta-pos-cadastro",
    persist_result=False,
    cache_policy=NO_CACHE,
)
def acionar_coleta_pos_cadastro(database: str) -> dict[str, str]:
    """Executa uma coleta imediata após cadastrar município e cultura.

    Args:
        database: Caminho da base SQLite compartilhada.

    Returns:
        Estado da coleta e data usada.

    Raises:
        RuntimeError: Se a coleta não terminar como Completed.
    """
    logger = logging.getLogger(__name__)
    reference = datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    logger.info(
        "Cadastro concluído no banco %s; acionando coleta %s.",
        database,
        reference,
    )
    collection_run = run_deployment(
        name="coletar-dados-climaticos/coleta-climatica-diaria",
        parameters={"referencia": reference},
        timeout=300,
        poll_interval=2,
        as_subflow=False,
        tags=["calango-agro", "cadastro-on-demand"],
    )
    collection_state = getattr(collection_run, "state", None)
    if collection_state is None or not collection_state.is_completed():
        raise RuntimeError(
            "A coleta após o cadastro não terminou como Completed."
        )

    return {
        "coleta": str(collection_state),
        "data": reference,
        "database": database,
    }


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
    acionar_coleta_pos_cadastro(database)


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
