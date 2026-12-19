# LangChain

## O que é e para que serve

LangChain organiza chamadas a modelos, mensagens e ferramentas. O Calango
usa um agente para responder perguntas com o contexto selecionado no painel.

## Funcionalidades

`create_agent` combina modelo, ferramentas e instruções; `invoke` executa
uma interação. O agente não substitui validação dos dados nem revisão humana.
O agente decide quando usar ferramentas disponíveis e compõe uma resposta a
partir do resultado. Descrições e anotações das ferramentas orientam o modelo,
mas não são uma barreira de autorização: valide entradas e limite o contexto
antes de montar a chamada. Mensagens e histórico influenciam as respostas e
podem fazer parte do trace.

## Exemplo didático sem chamadas externas

```python
from langchain_core.tools import tool

@tool
def unidade_temperatura() -> str:
    """Retorna a unidade usada no exemplo."""
    return "°C"

print(unidade_temperatura.invoke({}))
```

O exemplo demonstra uma ferramenta local, sem modelo nem envio de informações.

## No projeto

Trecho de `responder`, em `agente/chat.py`:

```python
agent = create_agent(
    model=model,
    tools=[consultar_dados_selecionados],
    system_prompt=f"{SYSTEM}\nContexto disponivel: {dados}",
)
result = agent.invoke(
    {"messages": [*messages, {"role": "user", "content": question}]},
    config={"recursion_limit": 8, "run_name": f"calango-agro-{origem}"},
)
answer = result["messages"][-1].text
```

Este trecho real configura e executa o agente em `agente/chat.py`.
`create_agent` combina modelo, ferramenta e instruções; `invoke` passa o
histórico validado e a nova pergunta. `recursion_limit` limita os passos do
agente e `run_name` identifica a chamada. A resposta é extraída da última
mensagem. A pergunta e o contexto são enviados à Groq; não inclua apólices ou
credenciais.

O fluxo conceitual de uma chamada é:

1. A interface valida a pergunta e as seleções de cidade e cultura.
2. O código prepara contexto climático e referências de produtividade.
3. LangChain chama o modelo; este pode solicitar a ferramenta de contexto.
4. O resultado da ferramenta volta ao agente e contribui para a resposta.

A ferramenta do Calango lê apenas o contexto selecionado; não executa SQL nem
faz buscas externas. Se o modelo não retornar uma informação apoiada pelos
dados, a resposta deve deixar a limitação clara.

## APIs principais e retorno

| API | Para que serve |
|---|---|
| `create_agent(model, tools, system_prompt)` | Combina um modelo, ferramentas permitidas e instruções. |
| `agent.invoke(input, config=...)` | Executa uma interação com mensagens e limites de execução. |
| `config.recursion_limit` | Limita o número de passos/iterações da interação. |
| `config.run_name` | Define o nome observável da execução. |
| `result["messages"]` | Dá acesso às mensagens, incluindo a resposta final. |

O exemplo local imprime `°C` e não precisa de credencial. No projeto, a
última mensagem da resposta é extraída como texto; o conteúdo depende da
pergunta, do modelo e do contexto. Ferramentas limitam o que o agente pode
consultar, mas não garantem que a resposta gerada esteja correta.

## Estado da execução, mensagens e limites

O retorno de `agent.invoke(...)` é uma estrutura com `messages`; mensagens
podem conter texto, metadados e chamadas de ferramentas. `HumanMessage`,
`AIMessage` e `SystemMessage` representam os papéis, enquanto o agente mantém
o fluxo de ferramenta e resposta. Leia o texto final de forma compatível com
a mensagem retornada e não assuma que toda resposta terá exatamente o formato
de uma execução bem-sucedida.

`config` de execução pode incluir `run_name`, `tags`, `metadata` e
`recursion_limit`. Limite passos para evitar ciclos e inclua metadados não
sensíveis. O estado passado ao agente deve conter só as mensagens necessárias;
históricos longos elevam custo, latência e exposição de dados.

```python
from langchain_core.messages import HumanMessage

entrada = {"messages": [HumanMessage(content="Explique o que é chuva.")]}
# Em um agente já configurado:
# resultado = agent.invoke(
#     entrada,
#     config={"run_name": "exemplo-clima", "recursion_limit": 6},
# )
# resposta = resultado["messages"][-1]
```

Este exemplo deliberadamente não invoca modelo. Em uma execução real,
`invoke` chama o provedor; o objeto final pode conter texto gerado e traces.
Registre o texto apenas conforme política de privacidade do produto.

### Ferramentas: definição, limites e retorno

Uma ferramenta é uma função tipada e descrita com `@tool`. A docstring informa
ao modelo quando usar a ferramenta e as anotações formam seu schema de
argumentos. Restringir ferramentas reduz o conjunto de ações disponíveis,
mas instruções do prompt não são controle de acesso; implemente no código
validação, escopo do usuário e autorização antes de executar qualquer ação.

```python
from langchain_core.tools import tool

@tool
def consultar_alerta(temperatura_c: float, chuva_mm: float) -> str:
    """Classifica limites didáticos de clima para um exemplo."""
    if temperatura_c >= 35 and chuva_mm < 1:
        return "Calor e pouca chuva: revisar risco."
    return "Sem alerta pelos limites didáticos."

print(consultar_alerta.invoke({"temperatura_c": 36, "chuva_mm": 0}))
```

```text
Calor e pouca chuva: revisar risco.
```

Os limites são exclusivamente didáticos e não definem risco agrícola real.
No painel, o agente só recebe o contexto municipal selecionado; não crie uma
ferramenta que aceite SQL arbitrário ou leia dados de outros usuários.

### Streaming e observabilidade

`agent.stream(...)` permite receber eventos gradualmente, dependendo do modo
de streaming escolhido. `run_name`, `tags` e `metadata` ajudam a identificar
execuções; a integração com LangSmith pode registrar prompts, respostas e
entradas de ferramenta. Inspecione dados enviados e configure consentimento,
redação de identificadores e retenção antes de ativar tracing.

## Referência ampliada das principais APIs: referência prática por biblioteca

## LangChain: visão de API

Orquestra agentes, modelos, mensagens e ferramentas.

Um agente decide tool calling e compõe mensagens. O contexto deve ser preparado e limitado pelo aplicativo. Ferramentas não são controle de acesso.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `agente/chat.py` cria agente, tool de contexto e limite de oito passos.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `create_agent` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `agent.invoke` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `agent.stream` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `create_react_agent` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AgentExecutor` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `recursion_limit` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `run_name` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `messages` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `tools` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `system_prompt` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `checkpoint` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from langchain_core.tools import tool
@tool
def unit()->str:
 """Return temperature unit."""
 return "°C"
print(unit.invoke({}))

```

Saída esperada:

```text
°C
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

print(version("langchain"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
