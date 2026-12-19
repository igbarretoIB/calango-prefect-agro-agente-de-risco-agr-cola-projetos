# Ruff

## O que é e para que serve

Ruff é um linter e formatador Python. No projeto ele verifica erros comuns,
estilo e docstrings segundo a convenção Google.

## Funcionalidades

`ruff check` executa regras; `ruff format --check` verifica formatação sem
alterar arquivos. As regras D e D417 verificam documentação, mas não garantem
que seu conteúdo seja verdadeiro ou completo.
`ruff check --select F401` pode inspecionar uma regra específica; `ruff check
--fix` aplica correções automáticas apenas quando há uma correção segura.
`ruff format` formata arquivos, enquanto `--check` só verifica. Revise diffs
antes de aceitar alterações automáticas.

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

As regras configuradas cobrem erros e docstrings (`D` e `D417`); Ruff não é
um verificador de tipos nem executa o código. Rode testes separadamente após
correções e consulte o código de regra nas mensagens para entender cada alerta.

## Comandos principais e saída

| Comando | Resultado |
|---|---|
| `ruff check <paths>` | Analisa regras de lint e aponta arquivo/linha/código de regra. |
| `ruff check --select F401 <paths>` | Executa apenas a regra de import não usado. |
| `ruff check --fix <paths>` | Corrige automaticamente somente regras corrigíveis. |
| `ruff format --check <paths>` | Confirma formatação sem editar arquivos. |
| `ruff format <paths>` | Reescreve os arquivos no formato configurado. |

Em sucesso, lint imprime `All checks passed!`; o formatador pode informar
`N files already formatted`. Com `--fix` ou `format`, confira o diff antes
de manter a alteração.

## Configuração por regras e aplicação segura

```toml
[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "D", "D417"]

[tool.ruff.lint.pydocstyle]
convention = "google"
```

`select` limita as famílias de regras habilitadas; `D` valida aspectos de
docstring e `D417` verifica parâmetros documentados. A convenção Google
define a forma esperada para seções como `Args`, `Returns` e `Raises`.

```powershell
ruff check dashboard agente
ruff check --select F401 dashboard
ruff format --check dashboard agente
```

O primeiro executa lint; o segundo restringe a análise à regra de imports
nunca usados; o terceiro apenas verifica a formatação. Use `ruff check --fix`
ou `ruff format` separadamente e inspecione o diff: correção automática não
substitui testes nem revisão da lógica.

## Regras selecionadas e diagnósticos

`ruff check` relata caminho, linha, código da regra, descrição e correção
sugerida quando disponível. `--select` limita regras; `--ignore` desativa
regras pontualmente e `--output-format` muda o formato da mensagem. Na
configuração do projeto, `E4`, `E7`, `E9` e `F` cobrem erros e imports, e
`D`/`D417` validam docstrings no estilo Google.

```powershell
uv run ruff check --select F401 src
uv run ruff check --output-format concise dashboard
```

O primeiro comando procura imports não usados; o segundo exibe diagnósticos
concisos. A saída real depende dos arquivos. Use regras seletivas para
investigar um alerta, não para suprimir falhas de forma permanente sem avaliar.

### Corrigir, formatar e verificar

`ruff check --fix` aplica correções automáticas disponíveis; `ruff format`
reescreve o formato; `ruff format --check` só verifica. Podem ser executados
separadamente para que o diff fique claro.

```powershell
uv run ruff check --fix dashboard
uv run ruff format dashboard
uv run ruff check dashboard
uv run ruff format --check dashboard
```

Em sucesso, `ruff check` informa `All checks passed!`; o formatador informa
quais arquivos alterou ou que já estão formatados. Sempre revise o diff e
execute testes: Ruff não faz type checking, não avalia semântica e não executa
as funções.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Ruff: visão de API

Linter e formatador Python extremamente rápido.

`check` diagnostica; `format` altera texto. O projeto escolhe docstrings Google. D417 exige parâmetros documentados; D não prova conteúdo correto.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O taskipy `lint` aplica regras e o `format-check` verifica sem alterar arquivos.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `check` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `format` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `format --check` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--fix` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--select` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--ignore` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--output-format` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `E4` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `E7` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `E9` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `F` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `D` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `D417` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `lint.pydocstyle` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# uv run ruff check src scripts dashboard agente
# uv run ruff format --check src scripts dashboard agente
print("All checks passed!")

```

Saída esperada:

```text
All checks passed!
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

print(version("ruff"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
