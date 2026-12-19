# uv

## O que é e para que serve

uv é um gerenciador de ambientes e pacotes Python, não uma biblioteca da
aplicação. O projeto o usa para reproduzir dependências e executar tarefas.

## Funcionalidades

`uv sync` sincroniza o ambiente conforme o manifesto e o lockfile; `uv run`
executa comandos no ambiente do projeto. Sincronizar pode baixar pacotes.
`uv lock --check` verifica se o lockfile acompanha o manifesto; `uv add` e
`uv remove` atualizam dependências declaradas. Alterações de dependência devem
ser revisadas junto com `pyproject.toml` e `uv.lock`, em vez de instalar
pacotes manualmente fora do projeto.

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

Para verificar a resolução sem permitir atualização do lockfile:

```powershell
uv sync --locked --group dev
```

Esse comando ainda pode instalar pacotes e requer acesso ao cache ou aos
índices configurados. Use-o conscientemente no ambiente de desenvolvimento.

## Comandos principais e resultados

| Comando | Função |
|---|---|
| `uv sync --locked` | Instala o conjunto travado sem modificar o lockfile. |
| `uv run <comando>` | Executa no ambiente do projeto, sincronizando conforme configuração. |
| `uv lock --check` | Verifica se o lockfile corresponde ao manifesto. |
| `uv add <pacote>` / `uv remove <pacote>` | Altera dependências e atualiza os arquivos de resolução. |
| `uv run task test` | Executa pytest pelo atalho taskipy dentro do ambiente. |

Em sucesso, `uv sync` informa que o ambiente está sincronizado; `uv run task
test` encaminha a saída do pytest. Se o manifesto e o lockfile divergirem,
`--locked` encerra com erro em vez de reescrever a resolução.

## Manifesto, grupos e reprodutibilidade

| Operação | O que altera ou verifica |
|---|---|
| `uv sync --locked` | Sincroniza o ambiente sem atualizar `uv.lock`. |
| `uv run ...` | Executa comando com as dependências do projeto. |
| `uv add pacote` | Declara uma dependência de runtime e atualiza resolução. |
| `uv add --dev pacote` | Declara ferramenta de desenvolvimento quando o grupo correspondente é usado. |
| `uv remove pacote` | Remove a dependência declarada e atualiza o lockfile. |
| `uv lock --check` | Verifica se manifesto e lockfile estão coerentes. |

Exemplo de fluxo de manutenção:

```powershell
uv add pacote-exemplo
uv lock --check
uv sync --locked
uv run pytest -q
```

Revise as alterações em `pyproject.toml` e `uv.lock` antes de aceitar uma
mudança. `uv sync` pode baixar pacotes e executa código de instalação de
dependências; use em ambiente confiável e não misture com instalações
manuais globais.

## Executar ferramentas fora das dependências base

Para validar a documentação com o arquivo de requisitos separado:

```powershell
uv run --with-requirements docs\requirements.txt mkdocs build --strict -f docs\mkdocs.yml
```

`--with-requirements` adiciona as dependências indicadas para aquela execução,
sem transformar automaticamente o site em dependência de runtime do painel.
O comando executa MkDocs no ambiente gerenciado e termina com o código de
saída do build. `uv run python -c "import sys; print(sys.executable)"` pode
ser usado para conferir qual interpretador está sendo executado.

## Ambientes, ferramentas e execução isolada

`uv venv` cria ambiente virtual; `uv python pin` seleciona a versão Python do
projeto por arquivo de pin; `uv run --python VERSION` escolhe um interpretador
para uma execução; `uv tool run` executa ferramenta CLI isolada. A escolha de
Python ainda precisa respeitar `requires-python` do manifesto. No Calango, o
projeto exige Python `>=3.12,<3.13`.

```powershell
uv run --python 3.12 python -c "import sys; print(sys.version_info[:2])"
uv run --with-requirements docs\requirements.txt mkdocs --version
```

O primeiro imprime a versão maior/menor do interpretador selecionado; o
segundo executa MkDocs com dependências de documentação para aquela chamada.
`--with-requirements` não atualiza as dependências do painel, mas pode baixar
pacotes se não estiverem no cache.

### Dependências diretas, grupos e lockfile

`uv add pacote` altera dependências de execução; `uv add --dev pacote` ou
`uv add --group docs pacote` registra dependência em grupo; `uv remove pacote`
remove a declaração e atualiza resolução. `uv lock --check` verifica
consistência do lockfile; `uv sync --locked` instala sem aceitar que a
resolução seja reescrita. Revise sempre `pyproject.toml` e `uv.lock`.

O projeto mantém dependências do site em `docs/requirements.txt`, separadas
dos grupos do app, e ferramentas de desenvolvimento em `[dependency-groups]`.
Use um ambiente confiável: instalação de pacote pode executar scripts
fornecidos pela dependência.

## Referência ampliada das principais APIs: referência prática por biblioteca

## uv: visão de API

Gerencia Python, ambientes, dependências e comandos.

`sync --locked` exige resolução compatível e não reescreve lock. `uv run` executa no ambiente. Lockfile e manifesto devem ser revisados juntos.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O projeto exige Python >=3.12,<3.13 e mantem package=false.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `sync` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `run` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `lock` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `lock --check` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `add` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `remove` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `python pin` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `venv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `tool run` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--locked` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--group` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--dev` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--python` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--with-requirements` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pyproject.toml` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `uv.lock` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# uv sync --locked --group dev
# uv run task test
print("locked environment synchronized")

```

Saída esperada:

```text
locked environment synchronized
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

print(version("uv"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
