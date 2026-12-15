"""Testes locais do diagnostico LangSmith, sem rede."""

import sys

import pytest
from langsmith.utils import LangSmithUserError

from scripts import diagnostico_langsmith, test_agent, test_langsmith_connection


@pytest.fixture(autouse=True)
def ambiente_isolado(monkeypatch):
    """Isola as variaveis utilizadas pelo diagnostico.

    Args:
        monkeypatch: Fixture para alterar o ambiente.
    """
    for nome in (
        "LANGSMITH_TRACING",
        "LANGSMITH_API_KEY",
        "LANGSMITH_API",
        "LANGSMITH_AGENT_ID",
        "LANGSMITH_AGENT_ENVIRONMENT",
        "LANGSMITH_PROJECT",
        "LANGCHAIN_PROJECT",
        "LANGCHAIN_SESSION",
    ):
        monkeypatch.delenv(nome, raising=False)


def test_diagnostico_normaliza_endereco_sem_expor_chave(monkeypatch, capsys):
    """Apresenta a presenca da chave e o endereco normalizado.

    Args:
        monkeypatch: Fixture para alterar o ambiente.
        capsys: Fixture para capturar a saida.
    """
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-ficticia")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    assert diagnostico_langsmith.diagnosticar() == {
        "kind": "AGENT",
        "id": "calango-agro",
        "environment": "LOCAL",
    }
    saida = capsys.readouterr().out
    assert "API KEY: True" in saida
    assert "chave-ficticia" not in saida


@pytest.mark.parametrize(
    "nome", ["LANGSMITH_PROJECT", "LANGCHAIN_PROJECT", "LANGCHAIN_SESSION"]
)
def test_diagnostico_rejeita_destinos_conflitantes(monkeypatch, nome):
    """Identifica cada variavel de projeto conflitante sem revelar seu valor.

    Args:
        monkeypatch: Fixture para alterar o ambiente.
        nome: Variavel de projeto em teste.
    """
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    monkeypatch.setenv(nome, "valor-privado")
    with pytest.raises(RuntimeError, match=nome) as erro:
        diagnostico_langsmith.diagnosticar()
    assert "valor-privado" not in str(erro.value)


def test_diagnostico_aceita_projeto_sem_destino_de_agente(monkeypatch, capsys):
    """Permite diagnosticar uma configuracao que usa somente projeto.

    Args:
        monkeypatch: Fixture para alterar o ambiente.
        capsys: Fixture para capturar a saida.
    """
    monkeypatch.setenv("LANGSMITH_PROJECT", "projeto-teste")
    monkeypatch.setenv("LANGSMITH_API", "chave-alternativa")
    assert diagnostico_langsmith.diagnosticar() is None
    saida = capsys.readouterr().out
    assert "API KEY: True" in saida
    assert "chave-alternativa" not in saida


def test_diagnostico_valida_agente(monkeypatch):
    """Sinaliza configuracao parcial ou ambiente de agente invalido.

    Args:
        monkeypatch: Fixture para alterar o ambiente.
    """
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    with pytest.raises(RuntimeError, match="juntos"):
        diagnostico_langsmith.diagnosticar()
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "invalido")
    with pytest.raises(LangSmithUserError):
        diagnostico_langsmith.diagnosticar()


@pytest.mark.parametrize("modulo", [test_agent, test_langsmith_connection])
def test_modo_diagnostico_nao_cria_cliente(monkeypatch, modulo):
    """Executa cada modo local sem criar cliente ou fazer requisicoes.

    Args:
        monkeypatch: Fixture para substituir dependencias externas.
        modulo: Script a verificar.
    """
    monkeypatch.setattr(sys, "argv", ["script", "--diagnostico"])
    monkeypatch.setattr(modulo, "load_dotenv", lambda **kwargs: None)

    def cliente_inesperado(*args, **kwargs):
        raise AssertionError("O diagnostico nao deve criar um cliente.")

    monkeypatch.setattr(modulo, "Client", cliente_inesperado)
    modulo.main()
