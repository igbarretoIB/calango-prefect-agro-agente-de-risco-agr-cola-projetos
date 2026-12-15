# python-dotenv

## O que é e para que serve

python-dotenv lê variáveis de um arquivo `.env` para o ambiente do processo.
Ele facilita a configuração local, mas não é um cofre de segredos.

## Funcionalidades

`load_dotenv` lê um arquivo; `override=False` preserva valores já definidos
no ambiente. Os valores ficam acessíveis por `os.environ`.

## Exemplo didático

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(".env"), override=False)
print("Modelo configurado:", bool(os.environ.get("GROQ_MODEL")))
```

O exemplo imprime apenas presença, nunca o conteúdo de credenciais. Crie o
arquivo somente em ambiente local protegido e não o envie ao Git.

## No projeto

Trecho de `main`, em `dashboard/app.py`:

```python
load_dotenv(ROOT / ".env", override=False)
```

O Compose também fornece variáveis ao container. Altere chaves com cuidado e
recrie o serviço autorizado quando necessário; não inclua segredos em capturas.
