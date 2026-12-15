"""Diagnostica o ambiente e testa a conexao com o LangSmith."""

import argparse
import os

from dotenv import load_dotenv
from langsmith import Client, traceable

if __package__:
    from .diagnostico_langsmith import diagnosticar
else:
    from diagnostico_langsmith import diagnosticar


def main():
    """Executa o diagnostico e, salvo quando solicitado, acessa o LangSmith."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostico", action="store_true", help="Nao acessa a rede.")
    args = parser.parse_args()
    load_dotenv(override=True)
    diagnosticar()
    if args.diagnostico:
        return

    api_key = os.getenv("LANGSMITH_API") or os.getenv("LANGSMITH_API_KEY")
    endpoint = os.getenv("LANGSMITH_ENDPOINT")
    project = os.getenv("LANGSMITH_PROJECT", "calango-agro")
    if not api_key or not api_key.strip():
        raise RuntimeError("API Key LangSmith nao encontrada.")
    if os.getenv("LANGSMITH_TRACING", "").strip().lower() != "true":
        raise RuntimeError("Configure LANGSMITH_TRACING=true para enviar o trace.")

    client = Client(
        api_key=api_key, api_url=endpoint or "https://api.smith.langchain.com"
    )

    @traceable(
        name="calango-langsmith-connection-test",
        client=client,
        project_name=project,
    )
    def testar_conexao():
        return {"status": "conexao_testada", "project": project}

    print("1. Verificando autenticacao e acesso aos projetos...")
    projects = list(client.list_projects(limit=10))
    print("Projetos acessiveis:", [p.name for p in projects])
    print("\n2. Enviando trace de teste...")
    print(testar_conexao())
    print("\n3. Aguardando envio...")
    client.flush()
    print("Envio finalizado; confirme o trace no projeto LangSmith.")


if __name__ == "__main__":
    main()
