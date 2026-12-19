# pytest-cov

## O que é e para que serve

pytest-cov integra o medidor de cobertura coverage.py ao pytest. Ele mostra
quais linhas foram executadas, não garante que os resultados sejam corretos.

## Funcionalidades

`--cov` habilita a medição; `--cov-report=term-missing` lista linhas ausentes e
`--cov-report=html:htmlcov` grava um relatório navegável.
Cobertura de linhas indica se cada linha foi executada; cobertura de branches
mede se os caminhos condicionais foram exercitados. Uma linha coberta pode
continuar produzindo resultado incorreto, portanto combine a métrica com
assertions relevantes.

## Exemplo didático e uso no projeto

Na raiz do projeto:

```powershell
uv run task coverage-headless
```

O comando executa os testes configurados, gera `htmlcov` e usa Playwright em
modo headless para abrir o relatório. Gera arquivos de cobertura na área de
trabalho; o Chromium deve estar instalado.

Trecho real de `scripts/coverage_report.py`:

```python
result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pytest",
        "--cov",
        "--cov-report=term-missing",
        "--cov-report=html:htmlcov",
    ],
    cwd=ROOT,
    check=False,
)
if result.returncode:
    return result.returncode
```

O script executa pytest com o mesmo interpretador Python, gera os relatórios
no diretório raiz e preserva o código de saída quando algum teste falha; só
depois disso abre o HTML pelo Playwright. Consulte `[tool.coverage.run]` em
`pyproject.toml` para módulos incluídos e arquivos de teste omitidos.

Também é possível gerar o relatório sem HTML para uma inspeção rápida:

```powershell
uv run pytest --cov=dashboard --cov-report=term-missing dashboard\test_servicos.py
```

Esse recorte mede apenas o módulo indicado e os testes selecionados; não deve
ser comparado diretamente com o resultado da suíte completa.

Uma execução isolada de 15/12/2026 sobre os dois testes de
`scripts/test_coverage_report.py` mediu **57% de linhas** em
`scripts/coverage_report.py`; não é a cobertura da suíte inteira. Veja o
[comando reproduzível, a tabela e sua interpretação](../testes.md#pytest-cov-medir-e-interpretar-cobertura)
e o [código comentado do script de automação](../testes.md#script-de-cobertura-e-navegador).

## Opções e saída do relatório

| Opção | Resultado |
|---|---|
| `--cov=modulo` | Mede o código importado do módulo selecionado. |
| `--cov-report=term` | Imprime resumo percentual no terminal. |
| `--cov-report=term-missing` | Lista linhas não executadas por arquivo. |
| `--cov-report=html:htmlcov` | Gera a navegação detalhada em `htmlcov/index.html`. |
| `--cov-branch` | Mede também caminhos condicionais quando habilitado. |

Exemplo de formato do terminal:

```text
Name                    Stmts   Miss  Cover   Missing
dashboard/servicos.py      42      3    93%   55-57
TOTAL                      42      3    93%
```

Os números acima ilustram a estrutura da tabela, não uma medição atual do
projeto. O percentual real depende do comando, dos testes selecionados e das
regras de exclusão.

## Cobertura de branch, limiar e formatos

`--cov-branch` mede decisões condicionais; `--cov-fail-under=N` faz a execução
falhar se a cobertura total ficar abaixo do limiar escolhido;
`--cov-report=xml:coverage.xml` gera saída para CI; `--cov-report=json`
produz dados estruturados. `--cov-reset` limpa acumulados de execuções
anteriores quando aplicável. Métricas devem corresponder ao escopo de testes
e configuração, não ser comparadas entre seleções diferentes.

```powershell
uv run pytest --cov=dashboard --cov-branch `
  --cov-report=term-missing --cov-report=html:htmlcov `
  dashboard\test_servicos.py
```

O terminal informa linhas cobertas/faltantes e o relatório interativo fica
em `htmlcov\index.html`. O conjunto acima mede somente os testes selecionados
e o pacote especificado; não representa cobertura total do repositório.

### Como ler um arquivo HTML de cobertura

`htmlcov/index.html` resume arquivos e percentuais; abrir um arquivo mostra
linhas executadas e linhas não cobertas, facilitando localizar caminhos
ausentes. O relatório do plugin não demonstra que o teste verificou o
resultado: escreva assertions sobre comportamento, erros e limites.

```text
Name                    Stmts   Miss Branch BrPart  Cover
dashboard/servicos.py      42      3     10      2    90%
TOTAL                      42      3     10      2    90%
```

Os números são ilustrativos; a coluna `BrPart` registra branches
parcialmente exercitados e o percentual real depende de `[tool.coverage.*]`,
dos testes executados e de filtros `omit`.

## Referência ampliada das principais APIs: referência prática por biblioteca

## pytest-cov: visão de API

Integra coverage.py ao pytest.

Cobertura de linha verifica execução, não validade. Branch mede caminhos alternativos. HTML fornece navegação por arquivo.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `scripts/coverage_report.py` executa pytest com termo e HTML, depois abre no Playwright.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `--cov` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov=package` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov-report=term-missing` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov-report=html:htmlcov` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov-report=xml` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov-branch` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--cov-fail-under` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Coverage.start` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `stop` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `report` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `html_report` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# uv run pytest --cov=dashboard --cov-branch #   --cov-report=term-missing --cov-report=html:htmlcov dashboard/test_servicos.py
print("htmlcov/index.html")

```

Saída esperada:

```text
htmlcov/index.html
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

print(version("pytest-cov"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
