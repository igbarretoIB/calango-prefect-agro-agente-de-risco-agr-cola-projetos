"""Diagnostico local das variaveis de rastreamento LangSmith."""

import os

from langsmith import AgentAddress, agent_address


def diagnosticar() -> AgentAddress | None:
    """Exibe a configuracao sem revelar a chave e identifica conflitos.

    Returns:
        Endereco normalizado do agente, ou None se nao houver destino de agente.

    Raises:
        RuntimeError: Se houver configuracao incompleta ou destinos conflitantes.
    """
    identificador = os.getenv("LANGSMITH_AGENT_ID", "").strip()
    ambiente = os.getenv("LANGSMITH_AGENT_ENVIRONMENT", "").strip()
    chave = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGSMITH_API", "")
    print("TRACING:", os.getenv("LANGSMITH_TRACING", ""))
    print("AGENT ID:", identificador)
    print("ENVIRONMENT:", ambiente)
    print("API KEY:", bool(chave.strip()))

    if bool(identificador) != bool(ambiente):
        raise RuntimeError(
            "Configure LANGSMITH_AGENT_ID e LANGSMITH_AGENT_ENVIRONMENT juntos."
        )

    endereco = agent_address(identificador, ambiente) if identificador else None
    print("ADDRESS:", endereco)
    conflitos = [
        nome
        for nome in ("LANGSMITH_PROJECT", "LANGCHAIN_PROJECT", "LANGCHAIN_SESSION")
        if os.getenv(nome, "").strip()
    ]
    if endereco and conflitos:
        raise RuntimeError(
            "Destino de agente e variaveis de projeto configurados ao mesmo tempo: "
            + ", ".join(conflitos)
            + ". Remova as variaveis de projeto ou o destino de agente."
        )
    return endereco
