# HTTPX

## O que é e para que serve

HTTPX oferece clientes HTTP síncronos e assíncronos, respostas tipadas e
ferramentas de transporte simulado. No projeto aparece no tratamento de erros
de integrações e em testes sem rede.

## Funcionalidades

`Client` reutiliza conexões; `MockTransport` simula respostas; `HTTPError`
agrupa erros relacionados a requisições HTTP.

## Exemplo didático

```python
import httpx

def responder(request):
    return httpx.Response(200, json={"status": "ok"})

with httpx.Client(transport=httpx.MockTransport(responder)) as client:
    response = client.get("https://example.invalid/health")
    print(response.json())
```

O transporte é simulado: nenhuma chamada é enviada ao endereço fictício.

## No projeto

Trecho de tratamento em `dashboard/app.py`:

```python
except httpx.HTTPError as exc:
    logger.error("Falha HTTP ao gerar relatório: %s", type(exc).__name__)
    return no_update, "Falha ao conectar ao Prefect. Verifique o servidor."
```

O fluxo exibe erro ao usuário e não retorna um PDF fictício de sucesso.
