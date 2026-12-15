# langchain-groq

## O que é e para que serve

`langchain-groq` integra modelos disponibilizados pela Groq ao LangChain.
O projeto usa `ChatGroq` como modelo do agente de chat e do relatório.

## Funcionalidades

`ChatGroq` configura modelo, credencial, temperatura, timeout e tentativas.
Uma chamada real depende da conta, disponibilidade do modelo e rede.

## Exemplo didático

```python
import os
from langchain_groq import ChatGroq
from pydantic import SecretStr

chave = os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_API")
if not chave:
    raise RuntimeError("Configure a chave no ambiente local.")
modelo = ChatGroq(model="openai/gpt-oss-120b", api_key=SecretStr(chave), timeout=30)
print("Cliente configurado; nenhuma pergunta foi enviada.")
```

Instanciar o cliente não prova autenticação nem gera resposta. Uma invocação
poderá enviar dados externos e gerar custos; não a execute com dados sensíveis.

## No projeto

Trecho de `agente/chat.py`:

```python
model = ChatGroq(
    model=os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b",
    api_key=SecretStr(api_key),
    temperature=0,
    timeout=30,
    max_retries=1,
)
```

O usuário pode escolher outro modelo via `GROQ_MODEL`, sujeito à conta.
