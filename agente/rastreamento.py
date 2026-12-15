"""Configuracao de rastreamento das operacoes do painel."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Literal

from langsmith import AgentAddress, Client, agent_address
from langsmith.run_trees import RunTree
from langsmith.utils import LangSmithUserError


class ConfiguracaoLangSmithError(ValueError):
    """Indica configuracao invalida do rastreamento LangSmith."""


def _configurar_rastreamento() -> tuple[bool, str]:
    valor = os.environ.get("LANGSMITH_TRACING", "").strip().lower()
    if valor not in ("", "false", "true"):
        raise ConfiguracaoLangSmithError("LANGSMITH_TRACING deve ser true ou false.")
    ativo = valor == "true"
    chave = os.environ.get("LANGSMITH_API_KEY") or os.environ.get("LANGSMITH_API", "")
    if ativo and not chave.strip():
        raise ConfiguracaoLangSmithError(
            "Configure LANGSMITH_API_KEY ou LANGSMITH_API para ativar o rastreamento."
        )
    projeto = os.environ.get("LANGSMITH_PROJECT", "").strip() or "calango-agro"
    return ativo, projeto


def configurar_destino() -> tuple[bool, str, AgentAddress | None]:
    """Valida o rastreamento e resolve o destino de agente ou projeto.

    Returns:
        Estado do rastreamento, projeto alternativo e endereco opcional do agente.

    Raises:
        ConfiguracaoLangSmithError: Se a configuracao for invalida.
    """
    ativo, projeto = _configurar_rastreamento()
    identificador = os.environ.get("LANGSMITH_AGENT_ID", "").strip()
    ambiente = os.environ.get("LANGSMITH_AGENT_ENVIRONMENT", "").strip()
    destino = None
    if ativo and (identificador or ambiente):
        if not identificador or not ambiente:
            raise ConfiguracaoLangSmithError(
                "Configure LANGSMITH_AGENT_ID e LANGSMITH_AGENT_ENVIRONMENT juntos."
            )
        try:
            destino = agent_address(identificador, ambiente)
        except LangSmithUserError as exc:
            raise ConfiguracaoLangSmithError(
                "Identificador ou ambiente LangSmith inválido."
            ) from exc
    return ativo, projeto, destino


@contextmanager
def rastrear_operacao(
    origem: Literal["seguro", "pdf"], *, entradas: dict | None = None
) -> Iterator[RunTree | None]:
    """Registra a operacao e uma falha generica, sem detalhes da excecao.

    Args:
        origem: Operacao local a identificar no LangSmith.
        entradas: Dados explicitamente selecionados para o trace.

    Yields:
        Execucao para registrar a saida, ou None com rastreamento desativado.
    """
    ativo, projeto, destino = configurar_destino()
    if not ativo:
        yield None
        return

    chave = os.environ.get("LANGSMITH_API_KEY") or os.environ.get("LANGSMITH_API")
    client = Client(api_key=chave)
    run = RunTree(
        name=f"calango-agro-{origem}",
        run_type="chain",
        inputs=entradas or {},
        tags=["calango-agro", origem],
        project_name=projeto if destino is None else None,
        address=destino,
        ls_client=client,
    )
    run.post()
    sucesso = False
    try:
        yield run
        sucesso = True
    finally:
        run.end(error=None if sucesso else "Falha na operação.")
        run.patch()
