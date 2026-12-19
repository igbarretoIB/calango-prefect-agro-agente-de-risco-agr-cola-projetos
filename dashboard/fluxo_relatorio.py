"""Fluxo Prefect para produzir relatorios do painel."""

import os
from datetime import datetime
from threading import Lock
from uuid import uuid4

import plotly.graph_objects as go
from prefect import flow, task
from prefect.cache_policies import NO_CACHE

from agente.chat import responder
from agente.rastreamento import rastrear_operacao
from dashboard.relatorio import gerar_pdf
from src.persistencia import salvar_relatorio_sqlite

_snapshots: dict[str, tuple[dict, list[go.Figure]]] = {}
_lock = Lock()

INSTRUCAO = (
    "Redija em português uma análise técnica de apoio estruturada para o relatório "
    "do município e cultura selecionados. Resuma as condições atuais e previsões, "
    "os desvios em relação às referências e a produtividade estadual. Explique as "
    "fontes e limitações. Use exclusivamente os dados fornecidos, sem inventar "
    "medições, limiares, diagnóstico, previsão municipal de produtividade ou "
    "conclusão de seguro. Identifique incertezas e recomende revisão por profissional. "
    "Não invente preços ou cotações, que não estão disponíveis no contexto. "
    "Não inclua tabelas nem gráficos; eles serão adicionados separadamente."
)


@task(name="recuperar-dados-do-painel", persist_result=False, cache_policy=NO_CACHE)
def recuperar_dados(identificador: str) -> tuple[dict, list[go.Figure]]:
    """Recupera o recorte autenticado e os graficos da memoria do painel.

    Args:
        identificador: Identificador temporario sem dados do municipio.

    Returns:
        Snapshot e figuras do painel.
    """
    with _lock:
        return _snapshots[identificador]


@task(name="redigir-analise-do-agente", persist_result=False, cache_policy=NO_CACHE)
def redigir_analise(contexto: dict) -> str:
    """Solicita ao agente uma analise dos dados publicos selecionados.

    Args:
        contexto: Dados publicos climaticos e de produtividade.

    Returns:
        Texto produzido pelo agente.
    """
    return responder(INSTRUCAO, contexto, origem="relatorio")


@task(name="gerar-pdf", persist_result=False, cache_policy=NO_CACHE)
def gerar_documento(snapshot: dict, analise: str, figuras: list[go.Figure]) -> bytes:
    """Produz o PDF a partir da analise e do recorte original.

    Args:
        snapshot: Dados selecionados.
        analise: Texto produzido pelo agente.
        figuras: Graficos exibidos no painel.

    Returns:
        PDF em memoria.
    """
    run_id = uuid4().hex
    created_at = datetime.now().isoformat()
    try:
        with rastrear_operacao("pdf"):
            pdf = gerar_pdf(snapshot, analise, figuras)
        salvar_relatorio_sqlite(
            run_id=run_id,
            created_at=created_at,
            status="Completed",
            snapshot=snapshot,
            pdf_bytes=len(pdf),
        )
        return pdf
    except Exception as exc:
        salvar_relatorio_sqlite(
            run_id=run_id,
            created_at=created_at,
            status="Failed",
            snapshot=snapshot,
            erro=type(exc).__name__,
        )
        raise


@flow(name="gerar-relatorio-agroclimatico", persist_result=False)
def fluxo_relatorio(identificador: str) -> bytes:
    """Encadeia recuperacao do painel, agente e geracao do PDF.

    Args:
        identificador: Identificador temporario do recorte na memoria.

    Returns:
        PDF gerado pelo fluxo.
    """
    snapshot, figuras = recuperar_dados(identificador)
    analise = redigir_analise(snapshot["contexto"])
    return gerar_documento(snapshot, analise, figuras)


def executar_fluxo(snapshot: dict, figuras: list[go.Figure]) -> bytes:
    """Executa o fluxo no processo do painel e remove os dados temporarios.

    Args:
        snapshot: Recorte autenticado da tela.
        figuras: Graficos associados ao recorte.

    Returns:
        PDF gerado pelo fluxo.

    Raises:
        RuntimeError: Se a API Prefect nao estiver configurada.
    """
    if not os.environ.get("PREFECT_API_URL"):
        raise RuntimeError("Configure PREFECT_API_URL para gerar o relatório.")
    identificador = uuid4().hex
    with _lock:
        _snapshots[identificador] = (snapshot, figuras)
    try:
        return fluxo_relatorio(identificador)
    finally:
        with _lock:
            del _snapshots[identificador]
