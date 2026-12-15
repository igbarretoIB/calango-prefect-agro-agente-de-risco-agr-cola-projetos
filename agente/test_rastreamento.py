"""Testes de rastreamento local sem acesso a servicos externos."""

import pytest

from agente.seguro import responder_seguro
from dashboard import fluxo_relatorio


@pytest.fixture
def eventos_langsmith(monkeypatch):
    """Captura eventos do SDK em memoria com credenciais ficticias."""
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-ficticia")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
    monkeypatch.delenv("LANGCHAIN_PROJECT", raising=False)
    monkeypatch.delenv("LANGCHAIN_SESSION", raising=False)
    eventos = []

    class ClienteFalso:
        def __init__(self, **kwargs):
            assert kwargs["api_key"] == "chave-ficticia"

        def create_run(self, **kwargs):
            eventos.append(("inicio", kwargs))

        def update_run(self, **kwargs):
            eventos.append(("fim", kwargs))

    monkeypatch.setattr("agente.rastreamento.Client", ClienteFalso)
    return eventos


def _verificar_eventos(eventos, nome, dados_privados, entradas=None):
    assert [tipo for tipo, _ in eventos] == ["inicio", "fim"]
    inicio = eventos[0][1]
    fim = eventos[1][1]
    assert inicio["name"] == nome
    assert inicio["inputs"] == (entradas or {})
    assert inicio["address"]["id"] == "calango-agro"
    assert inicio["address"]["environment"] == "LOCAL"
    assert fim["end_time"] is not None
    for dado in dados_privados:
        assert dado not in repr(eventos)


def test_seguro_rastreia_pergunta_historico_e_resposta(eventos_langsmith):
    """Registra a conversa ficticia sem enviar o dicionario da apolice."""
    historico = [
        {"role": "user", "content": "Pergunta anterior"},
        {"role": "assistant", "content": "Resposta anterior"},
    ]
    resposta = responder_seguro(
        "Cidade-ficticia",
        "Cultura-ficticia",
        {"temperature_current_c": 29, "rainfall_next_7d_mm": 8},
        {
            "precipitacao_minima_mm": 5,
            "temperatura_maxima_c": 35,
            "valor_segurado": 9876543,
        },
        pergunta="Qual a indenizacao?",
        historico=historico,
    )
    assert "Cidade-ficticia" in resposta
    _verificar_eventos(
        eventos_langsmith,
        "calango-agro-seguro",
        ["precipitacao_minima_mm", "valor_segurado"],
        {"pergunta": "Qual a indenizacao?", "historico": historico},
    )
    assert eventos_langsmith[1][1]["outputs"] == {"resposta": resposta}
    assert eventos_langsmith[1][1]["error"] is None


def test_pdf_rastreia_sem_enviar_documento_ou_snapshot(eventos_langsmith, monkeypatch):
    """Registra a criacao do PDF sem copiar os argumentos nem o resultado."""
    monkeypatch.setattr(
        fluxo_relatorio, "gerar_pdf", lambda *args: b"conteudo-particular-pdf"
    )
    resultado = fluxo_relatorio.gerar_documento.fn(
        {"apolice": "apolice-particular"}, "analise-particular", []
    )
    assert resultado == b"conteudo-particular-pdf"
    _verificar_eventos(
        eventos_langsmith,
        "calango-agro-pdf",
        ["apolice-particular", "analise-particular", "conteudo-particular-pdf"],
    )
    assert not eventos_langsmith[1][1]["outputs"]
    assert eventos_langsmith[1][1]["error"] is None


@pytest.mark.parametrize("origem", ["seguro", "pdf"])
def test_falha_e_generica_no_trace_mas_preservada_localmente(
    eventos_langsmith, monkeypatch, origem
):
    """Oculta detalhes da excecao no trace e preserva o erro original."""

    def falhar(*args):
        raise ValueError("erro-particular")

    if origem == "seguro":
        monkeypatch.setattr("agente.seguro.avaliar_risco", falhar)

        def executar():
            return responder_seguro(
                "Cidade",
                "Cultura",
                {"temperature_current_c": 29, "rainfall_next_7d_mm": 8},
                {
                    "precipitacao_minima_mm": 5,
                    "temperatura_maxima_c": 35,
                    "valor_segurado": 100,
                },
            )
    else:
        monkeypatch.setattr(fluxo_relatorio, "gerar_pdf", falhar)

        def executar():
            return fluxo_relatorio.gerar_documento.fn({}, "", [])

    with pytest.raises(ValueError, match="erro-particular"):
        executar()
    entradas = {"pergunta": None, "historico": []} if origem == "seguro" else None
    _verificar_eventos(
        eventos_langsmith, f"calango-agro-{origem}", ["erro-particular"], entradas
    )
    assert eventos_langsmith[1][1]["error"] == "Falha na operação."


def test_rastreamento_desativado_nao_cria_cliente(monkeypatch):
    """Nao cria cliente quando o rastreamento esta desligado."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")

    def cliente_inesperado(**kwargs):
        pytest.fail("O rastreamento desativado nao deve criar cliente.")

    monkeypatch.setattr("agente.rastreamento.Client", cliente_inesperado)
    monkeypatch.setattr(fluxo_relatorio, "gerar_pdf", lambda *args: b"pdf")
    assert fluxo_relatorio.gerar_documento.fn({}, "", []) == b"pdf"
    assert "Cidade" in responder_seguro(
        "Cidade",
        "Cultura",
        {"temperature_current_c": 29, "rainfall_next_7d_mm": 8},
        {
            "precipitacao_minima_mm": 5,
            "temperatura_maxima_c": 35,
            "valor_segurado": 100,
        },
    )


def test_rastreamento_local_usa_projeto_quando_nao_ha_agente(
    eventos_langsmith, monkeypatch
):
    """Usa o projeto alternativo para operacoes sem destino de agente."""
    monkeypatch.delenv("LANGSMITH_AGENT_ID")
    monkeypatch.delenv("LANGSMITH_AGENT_ENVIRONMENT")
    monkeypatch.setenv("LANGSMITH_PROJECT", "projeto-teste")
    monkeypatch.setattr(fluxo_relatorio, "gerar_pdf", lambda *args: b"pdf")
    assert fluxo_relatorio.gerar_documento.fn({}, "", []) == b"pdf"
    inicio = eventos_langsmith[0][1]
    assert inicio["session_name"] == "projeto-teste"
    assert "address" not in inicio
