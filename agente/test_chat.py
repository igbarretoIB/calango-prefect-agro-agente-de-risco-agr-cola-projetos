"""Testes do agente sem acesso ao provedor externo."""

from types import SimpleNamespace
import json

import httpx
import pytest
from langchain_groq import ChatGroq
from langchain_core.tracers.langchain import LangChainTracer
from langsmith import Client, get_tracing_context

from agente.chat import ConfiguracaoLangSmithError, _configurar_rastreamento, responder


@pytest.fixture(autouse=True)
def desativar_rastreamento_externo(monkeypatch):
    """Isola os testes da configuracao local do LangSmith."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGSMITH_ENDPOINT", "http://127.0.0.1:9")
    monkeypatch.delenv("LANGSMITH_AGENT_ID", raising=False)
    monkeypatch.delenv("LANGSMITH_AGENT_ENVIRONMENT", raising=False)
    monkeypatch.setattr(Client, "create_run", lambda *args, **kwargs: None)
    monkeypatch.setattr(Client, "update_run", lambda *args, **kwargs: None)
    monkeypatch.setattr(Client, "_send_multipart_req", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        Client, "_send_compressed_multipart_req", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(Client, "_post_batch_ingest_runs", lambda *args, **kwargs: None)


@pytest.mark.parametrize(
    ("configurado", "esperado"),
    [(None, "openai/gpt-oss-120b"), ("modelo-personalizado", "modelo-personalizado")],
)
def test_agente_usa_modelo_e_ferramenta_no_protocolo_groq(
    monkeypatch, configurado, esperado
):
    """Exercita o cliente Groq e a chamada de ferramenta sem rede externa."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    if configurado is None:
        monkeypatch.delenv("GROQ_MODEL", raising=False)
    else:
        monkeypatch.setenv("GROQ_MODEL", configurado)
    chamadas = []

    def resposta(request):
        body = json.loads(request.content)
        chamadas.append(body)
        if len(chamadas) == 1:
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "consultar_dados_selecionados",
                            "arguments": "{}",
                        },
                    }
                ],
            }
            finish_reason = "tool_calls"
        else:
            message = {"role": "assistant", "content": "Dados da cidade disponíveis."}
            finish_reason = "stop"
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-teste",
                "object": "chat.completion",
                "created": 1,
                "model": esperado,
                "choices": [
                    {"index": 0, "message": message, "finish_reason": finish_reason}
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                },
            },
        )

    cliente = httpx.Client(transport=httpx.MockTransport(resposta))
    monkeypatch.setattr(
        "agente.chat.ChatGroq", lambda **kwargs: ChatGroq(**kwargs, http_client=cliente)
    )
    try:
        assert responder("Como está o clima?", {"municipio": "Teste"}) == (
            "Dados da cidade disponíveis."
        )
    finally:
        cliente.close()
    assert len(chamadas) == 2
    assert all(chamada["model"] == esperado for chamada in chamadas)
    assert any(
        mensagem["role"] == "tool" and "Teste" in mensagem["content"]
        for mensagem in chamadas[1]["messages"]
    )


def test_agente_exige_chave_sem_enviar_requisicao(monkeypatch):
    """Recusa o envio quando nao ha credencial configurada.

    Args:
        monkeypatch: Fixture para isolar o ambiente.
    """
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API", raising=False)
    with pytest.raises(ValueError, match="GROQ_API_KEY ou GROQ_API"):
        responder("Qual a produtividade?", {})


def test_langsmith_aceita_alias_sem_rede(monkeypatch):
    """Reconhece o alias de chave ao habilitar o rastreamento."""
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    monkeypatch.setenv("LANGSMITH_API", "chave-de-teste")
    ativo, _ = _configurar_rastreamento()
    assert ativo is True


def test_agente_envia_contexto_e_expoe_ferramenta(monkeypatch):
    """Entrega somente a pergunta e os dados selecionados ao agente simulado.

    Args:
        monkeypatch: Fixture para substituir o modelo e o agente.
    """
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setattr("agente.chat.ChatGroq", lambda **kwargs: object())
    captured = {}

    def create_fake(**kwargs):
        captured.update(kwargs)

        class FakeAgent:
            def invoke(self, inputs, config):
                captured["inputs"] = inputs
                return {"messages": [SimpleNamespace(text="Referencia estadual.")]}

        return FakeAgent()

    monkeypatch.setattr("agente.chat.create_agent", create_fake)
    assert responder("Qual a media?", {"municipio": "Teste"}) == "Referencia estadual."
    assert "Teste" in captured["system_prompt"]
    assert "nao medida municipal nem previsao" in captured["system_prompt"]
    assert captured["tools"][0].invoke({}) == '{"municipio": "Teste"}'
    assert captured["inputs"]["messages"][0]["content"] == "Qual a media?"


def test_agente_aceita_alias_groq_api(monkeypatch):
    """Usa a variavel alternativa sem inserir a chave no contexto.

    Args:
        monkeypatch: Fixture para substituir o modelo e o agente.
    """
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("GROQ_API", "chave-alternativa-de-teste")
    captured = {}

    def fake_model(**kwargs):
        captured.update(kwargs)
        return object()

    class FakeAgent:
        def invoke(self, inputs, config):
            return {"messages": [SimpleNamespace(text="Resposta.")]}

    monkeypatch.setattr("agente.chat.ChatGroq", fake_model)
    monkeypatch.setattr("agente.chat.create_agent", lambda **kwargs: FakeAgent())
    assert responder("Como esta o clima?", {}) == "Resposta."
    assert captured["api_key"].get_secret_value() == "chave-alternativa-de-teste"
    assert "chave-alternativa-de-teste" not in repr(captured["api_key"])


def test_agente_recebe_historico_da_conversa(monkeypatch):
    """Inclui as mensagens anteriores no estado enviado ao LangChain."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setattr("agente.chat.ChatGroq", lambda **kwargs: object())
    captured = {}

    class FakeAgent:
        def invoke(self, inputs, config):
            captured.update(inputs)
            return {"messages": [SimpleNamespace(text="Resposta seguinte.")]}

    monkeypatch.setattr("agente.chat.create_agent", lambda **kwargs: FakeAgent())
    historico = [
        {"role": "user", "content": "Como está a chuva?"},
        {"role": "assistant", "content": "Choveu ontem."},
    ]
    assert responder("E amanhã?", {}, historico) == "Resposta seguinte."
    assert captured["messages"] == [
        *historico,
        {"role": "user", "content": "E amanhã?"},
    ]


@pytest.mark.parametrize("ativo", [False, True])
def test_rastreamento_do_agente_e_ferramenta_sem_rede(monkeypatch, ativo):
    """Captura spans LangChain reais sem enviar dados a Groq ou LangSmith."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", str(ativo).lower())
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-langsmith-de-teste")
    monkeypatch.setenv("LANGSMITH_PROJECT", "projeto-teste")
    criados = []
    finalizados = []
    monkeypatch.setattr(
        LangChainTracer,
        "_persist_run_single",
        lambda self, run: criados.append(
            (
                run.name,
                run.run_type,
                run.session_name,
                list(run.tags or []),
                repr(run.inputs),
            )
        ),
    )
    monkeypatch.setattr(
        LangChainTracer,
        "_update_run_single",
        staticmethod(lambda run: finalizados.append((run.name, repr(run.outputs)))),
    )
    respostas = iter(
        [
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call-1",
                        "type": "function",
                        "function": {
                            "name": "consultar_dados_selecionados",
                            "arguments": "{}",
                        },
                    }
                ],
            },
            {"role": "assistant", "content": "Resposta de teste."},
        ]
    )

    def resposta(request):
        message = next(respostas)
        return httpx.Response(
            200,
            json={
                "id": "teste",
                "object": "chat.completion",
                "created": 1,
                "model": "openai/gpt-oss-120b",
                "choices": [
                    {
                        "index": 0,
                        "message": message,
                        "finish_reason": "tool_calls"
                        if message.get("tool_calls")
                        else "stop",
                    }
                ],
            },
        )

    cliente = httpx.Client(transport=httpx.MockTransport(resposta))
    monkeypatch.setattr(
        "agente.chat.ChatGroq", lambda **kwargs: ChatGroq(**kwargs, http_client=cliente)
    )
    try:
        assert responder(
            "Pergunta fictícia", {"municipio": "Teste"}, origem="relatorio"
        ) == ("Resposta de teste.")
    finally:
        cliente.close()
    if ativo:
        assert any(
            nome == "calango-agro-relatorio"
            and projeto == "projeto-teste"
            and "relatorio" in tags
            and "Pergunta fictícia" in entradas
            for nome, _, projeto, tags, entradas in criados
        )
        assert any(
            tipo == "llm" and "Teste" in entradas for _, tipo, _, _, entradas in criados
        )
        assert any(tipo == "tool" for _, tipo, _, _, _ in criados)
        assert any(
            nome == "calango-agro-relatorio" and "Resposta de teste" in saidas
            for nome, saidas in finalizados
        )
    else:
        assert not criados
        assert not finalizados


@pytest.mark.parametrize(
    ("configuracao", "chave", "mensagem"),
    [("true", "", "LANGSMITH_API_KEY"), ("ativado", "chave", "LANGSMITH_TRACING")],
)
def test_rastreamento_invalido_interrompe_antes_da_chamada(
    monkeypatch, configuracao, chave, mensagem
):
    """Recusa configuracao invalida antes de criar o cliente do modelo."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", configuracao)
    monkeypatch.setenv("LANGSMITH_API_KEY", chave)
    with pytest.raises(ConfiguracaoLangSmithError, match=mensagem):
        responder("Pergunta fictícia", {})


def test_rastreamento_usa_destino_do_agente_em_vez_do_projeto(monkeypatch):
    """Encaminha o trace ao agente e ambiente sem contatar servicos externos."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_PROJECT", "projeto-antigo")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    contextos = []

    class FakeAgent:
        def invoke(self, *_args, **_kwargs):
            contextos.append(get_tracing_context())
            return {"messages": [SimpleNamespace(text="Resposta simulada.")]}

    monkeypatch.setattr("agente.chat.create_agent", lambda **kwargs: FakeAgent())
    assert responder("Pergunta fictícia", {}) == "Resposta simulada."
    assert contextos[0]["project_name"] is None
    assert contextos[0]["address"]["id"] == "calango-agro"
    assert contextos[0]["address"]["environment"] == "LOCAL"


def test_tracer_langchain_recebe_destino_do_agente(monkeypatch):
    """Verifica o destino do tracer com respostas de modelo simuladas."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_PROJECT", "projeto-antigo")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    destinos = []
    monkeypatch.setattr(
        LangChainTracer,
        "_persist_run_single",
        lambda self, run: destinos.append((run.name, self.address)),
    )
    monkeypatch.setattr(
        LangChainTracer, "_update_run_single", staticmethod(lambda run: None)
    )

    def resposta(_request):
        return httpx.Response(
            200,
            json={
                "id": "teste",
                "object": "chat.completion",
                "created": 1,
                "model": "openai/gpt-oss-120b",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": "Resposta simulada.",
                        },
                        "finish_reason": "stop",
                    }
                ],
            },
        )

    cliente = httpx.Client(transport=httpx.MockTransport(resposta))
    monkeypatch.setattr(
        "agente.chat.ChatGroq", lambda **kwargs: ChatGroq(**kwargs, http_client=cliente)
    )
    try:
        assert responder("Pergunta fictícia", {}) == "Resposta simulada."
    finally:
        cliente.close()
    assert any(
        nome == "calango-agro-chat"
        and destino is not None
        and destino["id"] == "calango-agro"
        and destino["environment"] == "LOCAL"
        for nome, destino in destinos
    )


@pytest.mark.parametrize(
    ("identificador", "ambiente"),
    [("calango-agro", ""), ("", "local"), ("calango-agro", "invalido")],
)
def test_rastreamento_rejeita_destino_incompleto_ou_invalido(
    monkeypatch, identificador, ambiente
):
    """Rejeita destino incorreto antes de chamar o agente."""
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", identificador)
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", ambiente)
    with pytest.raises(ConfiguracaoLangSmithError):
        responder("Pergunta fictícia", {})


@pytest.mark.parametrize(
    "historico",
    [
        [{"role": "system", "content": "Instrução não autorizada"}],
        [{"role": "system", "content": "x"}, {"role": "assistant", "content": "y"}],
        [{"role": "user", "content": "x"}],
        [{"role": "user", "content": "x"}, {"role": "assistant", "content": ""}],
    ],
)
def test_agente_rejeita_historico_invalido(historico):
    """Nao aceita papeis privilegiados nem conversa incompleta."""
    with pytest.raises(ValueError, match="Histórico"):
        responder("Pergunta", {}, historico)
