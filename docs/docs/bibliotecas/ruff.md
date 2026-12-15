# Ruff

## O que é e para que serve

Ruff é um linter e formatador Python. No projeto ele verifica erros comuns,
estilo e docstrings segundo a convenção Google.

## Funcionalidades

`ruff check` executa regras; `ruff format --check` verifica formatação sem
alterar arquivos. As regras D e D417 verificam documentação, mas não garantem
que seu conteúdo seja verdadeiro ou completo.

## Exemplo didático e uso no projeto

```powershell
uv run task lint
uv run task format-check
```

Ambos operam nos diretórios configurados; não executam os testes. Trecho real
de `pyproject.toml`:

```toml
[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "D", "D417"]

[tool.ruff.lint.pydocstyle]
convention = "google"
```

Os comandos do projeto não cobrem necessariamente todos os diretórios do
repositório; confira `[tool.taskipy.tasks]` para o escopo.

Na verificação de 15/12/2026, o lint retornou `All checks passed!` e a
verificação de formato informou `32 files already formatted`. Esses resultados
são de uma execução específica. Veja os
[comandos, regras e interpretação](../testes.md#ruff-regras-e-formatacao).
