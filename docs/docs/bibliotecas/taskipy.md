# taskipy

## O que é e para que serve

taskipy fornece atalhos nomeados para comandos definidos em `pyproject.toml`.
Eles ajudam a repetir testes, lint, execução do painel e da API.

## Funcionalidades

Cada entrada em `[tool.taskipy.tasks]` associa um nome a um comando; `task nome`
o executa no ambiente ativo. `uv run` prepara o ambiente do projeto.

## Exemplo didático e uso no projeto

Trecho real de `pyproject.toml`:

```toml
test = "pytest"
dataset = "python -m src.dataset"
coverage = "python scripts/coverage_report.py"
coverage-headless = "python scripts/coverage_report.py --headless"
lint = "ruff check src scripts dashboard agente"
format-check = "ruff format --check src scripts dashboard agente"
```

Para verificar apenas o linter:

```powershell
uv run task lint
```

Não execute `task dataset` casualmente: ele recria dados analíticos da base
configurada. Faça backup e confira [Bases de dados](../bases_de_dados.md).

Liste comandos com `uv run --no-sync task --list`. Para selecionar testes,
os argumentos são encaminhados ao pytest:

```powershell
uv run --no-sync task test -q scripts\test_coverage_report.py
```

Na execução isolada de 15/12/2026, os dois testes passaram com um aviso do
plugin de testes do Dash. Consulte o
[guia detalhado de tarefas e saídas](../testes.md#taskipy-automatizar-os-comandos).
