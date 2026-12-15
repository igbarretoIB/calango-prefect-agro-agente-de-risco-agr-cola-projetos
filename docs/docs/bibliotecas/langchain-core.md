# LangChain Core

## O que é e para que serve

`langchain-core` fornece abstrações compartilhadas do ecossistema LangChain,
incluindo ferramentas e mensagens. O projeto importa `tool` diretamente.

## Funcionalidades

O decorador `@tool` cria uma ferramenta com nome, descrição e validação de
argumentos para ser usada por um agente.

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
@tool
def consultar_dados_selecionados() -> str:
    """Retorna o clima e as referencias da cidade e cultura selecionadas."""
    return dados
```

`dados` é o JSON do contexto selecionado, preparado pela função externa.
A ferramenta não faz pesquisa na internet.
