"""Diagnostica o ambiente e testa o destino de agente no LangSmith."""

import argparse
import os

from dotenv import load_dotenv
from langsmith import Client, traceable, tracing_context

if __package__:
    from .diagnostico_langsmith import diagnosticar
else:
    from diagnostico_langsmith import diagnosticar


def main():
    """Executa o diagnostico e, salvo quando solicitado, envia um trace de teste."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostico", action="store_true", help="Nao acessa a rede.")
    args = parser.parse_args()
    load_dotenv(override=True)
    address = diagnosticar()
    if args.diagnostico:
        return
    if not address:
        raise RuntimeError(
            "Configure o identificador e o ambiente do agente LangSmith."
        )

    api_key = os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGSMITH_API")
    if not api_key or not api_key.strip():
        raise RuntimeError("API Key LangSmith nao encontrada.")
    endpoint = os.getenv("LANGSMITH_ENDPOINT") or "https://api.smith.langchain.com"
    client = Client(api_key=api_key, api_url=endpoint)

    @traceable(name="calango-agent-address-test", client=client)
    def testar_tracing():
        return {
            "status": "success",
            "message": "Teste de tracing do Calango Agro",
        }

    print("Enviando teste para:", address)
    with tracing_context(enabled=True, address=address, client=client):
        resultado = testar_tracing()
    print("Resultado:", resultado)
    client.flush()
    print("Envio finalizado; confirme o trace no LangSmith.")


if __name__ == "__main__":
    main()
