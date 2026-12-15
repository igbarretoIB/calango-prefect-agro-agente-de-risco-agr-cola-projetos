# Uvicorn

## O que é e para que serve

Uvicorn executa aplicações ASGI, como FastAPI. No projeto, serve a API
meteorológica tanto no ambiente local quanto no container.

## Funcionalidades

O argumento `modulo:objeto` identifica a aplicação; `--host` e `--port`
definem o endereço de escuta. Em um computador local prefira `127.0.0.1`.

## Exemplo didático

Com o arquivo `exemplo.py` criado na página [FastAPI](fastapi.md):

```powershell
uvicorn exemplo:app --host 127.0.0.1 --port 8000
```

O comando mantém um processo em execução. Use outra porta se estiver ocupada e
pressione Ctrl+C ao finalizar.

## No projeto

Trecho literal de `[tool.taskipy.tasks]`, em `pyproject.toml`:

```toml
api = "uvicorn api.app:app --app-dir prefect\\prefect-workers --host 127.0.0.1 --port 8000"
```

Execute por `uv run task api` na raiz. No Docker, a escuta interna e a
publicação de portas seguem a configuração do Compose.
