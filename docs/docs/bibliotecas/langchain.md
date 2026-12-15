# LangChain

## O que é e para que serve

LangChain organiza chamadas a modelos, mensagens e ferramentas. O Calango
usa um agente para responder perguntas com o contexto selecionado no painel.

## Funcionalidades

`create_agent` combina modelo, ferramentas e instruções; `invoke` executa
uma interação. O agente não substitui validação dos dados nem revisão humana.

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
```

O agente recebe contexto e histórico limitados. Ao ser invocado, a pergunta e
o contexto são enviados à Groq; nunca forneça apólices ou credenciais.
