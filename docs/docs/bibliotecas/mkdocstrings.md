# mkdocstrings

## O que é e para que serve

mkdocstrings é um plugin MkDocs que gera referências a partir de docstrings,
assinaturas e código-fonte. O handler Python do projeto segue estilo Google.

## Funcionalidades

Uma diretiva `::: modulo.objeto` insere documentação automaticamente.
Opções do handler controlam caminhos de importação, membros e exibição do código.
O handler Python usa a introspecção e pode renderizar assinaturas, atributos,
docstrings e objetos membros. A configuração de busca de módulos define onde
importar o código durante o build; documentação dinâmica pode, portanto,
executar a importação dos módulos selecionados.

## Exemplo didático

Em uma página Markdown de um projeto configurado:

```text
::: meu_pacote.meu_modulo.minha_funcao
```

O objeto precisa existir no caminho de busca do handler. Esse texto é uma
diretiva de documentação, não um comando de terminal.

## No projeto

Trecho de `docs/mkdocs.yml`:

```yaml
plugins:
  - mkdocstrings:
      handlers:
        python:
          paths:
            - .
          options:
            docstring_style: google
            members: true
            members_order: source
            show_signature: true
            show_source: true
```

O handler procura módulos a partir da raiz do repositório, interpreta as
docstrings no formato Google e mostra membros, assinaturas e código-fonte. A
referência gerada pode ser consultada em [Código e docstrings](../codigo.md).
Uma importação ou docstring inválida pode produzir aviso e impedir o build
estrito.

Uma página pode documentar um módulo público e seus membros:

```markdown
::: src.dataset
    options:
      members:
        - rebuild_database
```

O caminho só é válido quando o diretório do projeto foi incluído no caminho
Python do MkDocs. Limitar os membros publicados mantém a referência focada e
evita expor implementações internas por acidente.

## Documentar módulo, membros e fonte

```markdown
::: src.indicadores
    options:
      members:
        - produtividade
        - referencia_estadual
      members_order: source
      show_signature: true
      show_source: true
```

O nome após `:::` é um caminho Python, não um caminho Markdown. `members`
seleciona símbolos públicos a incluir; `members_order` mantém a organização do
código; `show_signature` expõe parâmetros e tipos; `show_source` mostra a
implementação. O handler precisa importar o módulo durante o build, então
dependências, caminho de importação e efeitos de inicialização importam.
**Saída:** a página traz seções por função com assinatura, docstring Google e
código da função selecionada.

## Opções principais e saída gerada

| Opção | Efeito |
|---|---|
| `paths` | Define diretórios nos quais o handler Python procura os módulos. |
| `members` | Inclui membros documentáveis do módulo ou uma lista escolhida. |
| `members_order: source` | Mantém a ordem declarada no código-fonte. |
| `docstring_style: google` | Interpreta seções Google como `Args`, `Returns` e `Raises`. |
| `show_signature` | Mostra assinaturas e parâmetros. |
| `show_source` | Inclui a implementação dos membros documentados. |

A saída é uma seção HTML com título, assinatura, docstring e fonte, como a
referência de `rebuild_database`. Se o módulo não puder ser importado ou o
nome não existir, o build estrito deve apontar o problema em vez de gerar uma
referência fictícia.

## Filtrar membros e configurar docstrings

`filters` permite restringir símbolos publicados, `show_root_heading` mostra
título do módulo, `show_root_toc_entry` controla entrada no índice e
`members_order: source` preserva ordem do arquivo. `docstring_style: google`
interpreta `Args`, `Returns` e `Raises`. É possível selecionar apenas alguns
membros com uma lista explícita para evitar publicar internals.

```yaml
plugins:
  - mkdocstrings:
      handlers:
        python:
          options:
            docstring_style: google
            members:
              - criar_app
              - obter_contexto
            members_order: source
            show_signature: true
            show_source: false
```

A página resultante mostra apenas os nomes selecionados e suas assinaturas
e docstrings; `show_source: false` omite corpo de código. Essa seleção
depende do caminho do módulo e dos nomes públicos corretos.

### Escrever docstring que aparece na referência

```python
def calcular_desvio(observado: float, referencia: float) -> float:
    """Calcula a diferença entre observado e referência.

    Args:
        observado: Valor medido.
        referencia: Valor usado como comparação.

    Returns:
        Diferença em unidades do indicador.

    Raises:
        ValueError: Se a referência não for finita.
    """
    return observado - referencia
```

Com handler Python e estilo Google, a referência separa parâmetros, retorno
e exceções. A qualidade dessa página depende da docstring real; o plugin não
deduz intenção nem verifica precisão dos exemplos.

## Referência ampliada das principais APIs: referência prática por biblioteca

## mkdocstrings: visão de API

Gera referência Python a partir de código/docstrings.

A diretiva `:::` importa o módulo no build. Docstring Google precisa de `Args`, `Returns`, `Raises`. O handler executa/importa o módulo.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `codigo.md` usa o handler para documentar módulos do projeto.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `handlers.python` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `paths` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `members` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `members_order` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `filters` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `docstring_style` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `show_signature` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `show_source` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `show_root_heading` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `show_root_toc_entry` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `::: module.object` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `inherited_members` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
directive="::: src.dataset
    options:
      members:
        - rebuild_database"
print(directive.startswith("::: "))

```

Saída esperada:

```text
True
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

print(version("mkdocstrings"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
