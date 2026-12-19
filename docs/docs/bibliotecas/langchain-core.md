# LangChain Core

## O que é e para que serve

`langchain-core` fornece abstrações compartilhadas do ecossistema LangChain,
incluindo ferramentas e mensagens. O projeto importa `tool` diretamente.

## Funcionalidades

O decorador `@tool` cria uma ferramenta com nome, descrição e validação de
argumentos para ser usada por um agente.
O schema de argumentos é derivado das anotações de tipo e pode ser inspecionado
com `args_schema`. `invoke` chama uma ferramenta individualmente; no agente,
é o modelo que seleciona uma ferramenta conforme as instruções e o contexto.
Mensagens padronizam papéis como `system`, `human` e `assistant`.

## Exemplo didático

```python
from langchain_core.tools import tool

@tool
def dobro(valor: int) -> int:
    """Calcula o dobro de um inteiro."""
    return 2 * valor

print(dobro.invoke({"valor": 3}))  # 6
```

Uma docstring clara descreve a ação; a anotação define o tipo do argumento.

## No projeto

Trecho de `agente/chat.py`:

```python
dados = json.dumps(contexto, ensure_ascii=False, allow_nan=False)

@tool
def consultar_dados_selecionados() -> str:
    """Retorna o clima e as referencias da cidade e cultura selecionadas."""
    return dados
```

`json.dumps` converte o contexto previamente selecionado em texto e rejeita
valores numéricos inválidos. `@tool` registra a função com nome e descrição
para o agente; ela retorna apenas esse contexto e não faz consultas ao banco
ou à internet.

Exemplo de inspeção do contrato criado pelo decorador:

```python
print(dobro.name)
print(dobro.args_schema.model_json_schema())
```

O schema ajuda a documentar uma integração, mas não garante que o modelo
interprete corretamente a intenção do usuário; os efeitos da ferramenta ainda
precisam ser limitados pelo código.

## APIs principais e resultado

| API | Função |
|---|---|
| `@tool` | Expõe uma função com nome, docstring e schema de argumentos. |
| `tool.invoke({...})` | Executa a ferramenta com os valores fornecidos. |
| `tool.name` | Informa o nome registrado. |
| `tool.args_schema` | Permite inspecionar tipos e campos aceitos. |
| `model_json_schema()` | Serializa o contrato de argumentos em JSON Schema. |

O exemplo imprime `6`. O schema de `dobro` descreve `valor` como inteiro
obrigatório; a ferramenta do Calango, por sua vez, não recebe argumentos e
retorna o contexto preparado no painel. O modelo não ganha acesso direto ao
banco ao receber uma ferramenta LangChain.

## Mensagens padronizadas

```python
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

mensagens = [
    SystemMessage(content="Responda usando o contexto disponível."),
    HumanMessage(content="Qual é a unidade da temperatura?"),
    AIMessage(content="°C"),
]
print([mensagem.type for mensagem in mensagens])
```

```text
['system', 'human', 'ai']
```

Essas classes padronizam a autoria da mensagem para os adaptadores de modelo.
Uma chamada `tool.invoke({"valor": 3})` executa ferramenta individualmente;
quando ela é entregue a um agente, cabe ao agente decidir se deve chamá-la.

## Templates, pipelines e parsers

`ChatPromptTemplate` declara mensagens com placeholders; `MessagesPlaceholder`
insere histórico existente. `RunnableLambda` adapta uma função Python a uma
etapa executável e `StrOutputParser` converte a saída textual de um modelo em
string. Runnables podem ser encadeados com `|`; o tipo de entrada/saída de
cada etapa precisa ser compatível.

```python
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

prompt = ChatPromptTemplate.from_messages([
    ("system", "Responda em uma frase."),
    ("human", "Qual é a unidade da temperatura?"),
])
mensagens = prompt.invoke({})
print([mensagem.type for mensagem in mensagens.messages])
print(StrOutputParser().invoke("A unidade é °C."))
```

```text
['system', 'human']
A unidade é °C.
```

O template cria mensagens sem chamar um provedor. `StrOutputParser` neste
exemplo recebe texto já existente; em um pipeline real, conecte-o depois de
um modelo com `prompt | modelo | StrOutputParser()`. A última forma faz
requisição externa ao invocar a cadeia.

### Esquema e execução de ferramentas

O schema de uma ferramenta pode ser inspecionado para verificar nome e
argumentos, e `invoke` pode ser usado em teste unitário. Ferramentas LangChain
não deveriam executar efeitos colaterais em testes sem mocks ou dados
isolados.

```python
from langchain_core.tools import tool

@tool
def soma(a: int, b: int) -> int:
    """Soma dois valores inteiros."""
    return a + b

print(soma.name, soma.invoke({"a": 2, "b": 5}))
print(sorted(soma.args_schema.model_fields))
```

```text
soma 7
['a', 'b']
```

`args_schema` é baseado em Pydantic no ambiente do projeto. Mensagens
`ToolMessage` associam o resultado de uma ferramenta ao ciclo de conversa;
use-as no fluxo de agente, não como saída inventada pelo código de interface.

## Referência ampliada das principais APIs: referência prática por biblioteca

## LangChain Core: visão de API

Fornece mensagens, ferramentas, prompts e abstrações Runnable.

`@tool` cria schema por tipos/docstring. Runnables encadeiam etapas com `|`. Mensagens padronizam papéis. `invoke` executa uma etapa.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 A tool `consultar_dados_selecionados` retorna JSON do contexto sem consultar banco.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `tool` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BaseTool` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BaseMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `HumanMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AIMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `SystemMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ToolMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ChatPromptTemplate` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RunnableLambda` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `StrOutputParser` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Runnable` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `invoke` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `stream` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from langchain_core.tools import tool
@tool
def sum_values(a:int,b:int)->int:
 """Add two integers."""
 return a+b
print(sum_values.invoke({"a":2,"b":5}))

```

Saída esperada:

```text
7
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

print(version("langchain-core"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
