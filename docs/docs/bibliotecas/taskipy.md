# taskipy

## O que é e para que serve

taskipy fornece atalhos nomeados para comandos definidos em `pyproject.toml`.
Eles ajudam a repetir testes, lint, execução do painel e da API.

## Funcionalidades

Cada entrada em `[tool.taskipy.tasks]` associa um nome a um comando; `task nome`
o executa no ambiente ativo. `uv run` prepara o ambiente do projeto.
Taskipy encaminha argumentos posicionais ao comando configurado, o que permite
restringir uma tarefa de testes. As tarefas são atalhos de shell, não uma fila
de jobs, e herdam diretório de trabalho e variáveis de ambiente do processo.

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

Para inspecionar o comando vinculado a uma tarefa, consulte `[tool.taskipy.tasks]`
no manifesto; por exemplo, `coverage-headless` chama o mesmo script de
cobertura com a opção `--headless`. Isso mantém a execução interativa e a
execução automatizada coerentes.

## Criar uma tarefa com argumentos

```toml
[tool.taskipy.tasks]
test = "pytest"
lint = "ruff check src scripts"
```

Execute `uv run task lint` para acionar o Ruff. Para selecionar um teste:

```powershell
uv run task test -q src\test_carteira_risco.py
```

Taskipy encaminha o comando e argumentos ao processo filho e repassa seu
código de saída. A saída esperada é a do pytest/Ruff, não uma mensagem
fabricada pelo taskipy; erro do comando faz a tarefa terminar em falha.

## Recursos principais e saídas

| Recurso | Função |
|---|---|
| `[tool.taskipy.tasks]` | Mapeia nomes de tarefa para comandos shell. |
| `uv run task --list` | Lista as tarefas disponíveis. |
| `uv run task lint` | Executa o comando Ruff associado a `lint`. |
| `uv run task test -q ...` | Encaminha opções/seletores à tarefa configurada. |
| Código de saída | Repassa sucesso ou falha do comando chamado. |

Exemplo: `uv run task lint` executa `ruff check src scripts dashboard agente`;
em sucesso, o Ruff mostra `All checks passed!`. Taskipy não interpreta nem
valida o resultado do linter, apenas executa o comando configurado.

### Variáveis, argumentos e código de saída

Uma tarefa pode encaminhar argumentos ao programa configurado, como opções e
seletores do pytest. O diretório corrente e variáveis de ambiente são os do
processo que chamou taskipy. O código de saída do subprocesso é propagado:
zero sinaliza sucesso convencional e valor não zero indica falha, permitindo
uso em scripts/CI.

```toml
[tool.taskipy.tasks]
test = "pytest"
test-fast = "pytest -q"
docs = "mkdocs build --strict -f docs/mkdocs.yml"
```

Depois de declarar as tarefas:

```powershell
uv run task test-fast
uv run task test -q dashboard\test_servicos.py
```

O primeiro invoca pytest silencioso; o segundo acrescenta seletor e opções à
tarefa `test`. Os resultados exibidos são do pytest, e qualquer teste que
falhar faz a tarefa retornar status de erro. No repositório, use as tarefas
existentes do `pyproject.toml` em vez de copiar essa configuração didática.

## Referência ampliada das principais APIs: referência prática por biblioteca

## taskipy: visão de API

Cria tarefas nomeadas em `pyproject.toml`.

Taskipy executa o comando configurado e repassa argumentos/código de saída. Não é scheduler; não cria fila, cron ou deployment.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O projeto expõe test, dataset, coverage, lint, format-check, dashboard e api.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `[tool.taskipy.tasks]` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `uv run task` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `task --list` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `command` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `arguments` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `exit code` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `test` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `lint` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `format-check` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `coverage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dataset` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dashboard` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `api` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# pyproject.toml
# test = "pytest"
# uv run task test -q dashboard/test_servicos.py
print("pytest task forwarding arguments")

```

Saída esperada:

```text
pytest task forwarding arguments
```

## Composição recomendada

- Instancie o objeto principal antes de chamar operações dependentes.
- Use parâmetros explícitos e tipos válidos.
- Para rede, configure timeout e exceções específicas.
- Para arquivos, feche recursos em `finally` ou gerenciadores de contexto.
- Para dados externos, valide o schema mesmo com status HTTP positivo.
- Para dados sensíveis, evite logar credenciais, payload integral ou segredo.

## Erros comuns e diagnóstico

| Sintoma | Causa provável | Verificação |
|---|---|---|
| Objeto vazio ou `None` | Falha de configuração, arquivo, CRS ou entrada ausente | Validar entrada antes da chamada |
| Exceção de conexão | Serviço/host/navegador indisponível | Configurar timeout e transporte local |
| Resultado incompatível | Mudança de versão ou schema externo | Conferir lockfile e contrato |
| Erro ocorre sem efeito visível | Callback ou processo não propagou estado | Registrar fase e limpar estado antigo |
| Resultado parecer correto mas não ser válido | Cobertura não prova semântica nem precisão | Executar assertion e teste de limite |

## Versão instalada

```python
from importlib.metadata import version

print(version("taskipy"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
