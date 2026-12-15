# uv

## O que é e para que serve

uv é um gerenciador de ambientes e pacotes Python, não uma biblioteca da
aplicação. O projeto o usa para reproduzir dependências e executar tarefas.

## Funcionalidades

`uv sync` sincroniza o ambiente conforme o manifesto e o lockfile; `uv run`
executa comandos no ambiente do projeto. Sincronizar pode baixar pacotes.

## Exemplo didático e uso no projeto

Na raiz:

```powershell
uv sync --locked
uv run task test
```

`--locked` exige lockfile compatível com o manifesto e evita atualizá-lo.
Os testes podem exigir serviços ou navegadores, dependendo da seleção.

Trecho de `pyproject.toml`:

```toml
[tool.uv]
package = false
```

Essa configuração mantém o repositório como aplicação, sem instalá-lo como
pacote próprio. Veja as tarefas em `[tool.taskipy.tasks]`.
