# FastAPI

## O que é e para que serve

FastAPI constrói APIs HTTP com validação baseada em tipos e OpenAPI. A API
climática do projeto recebe coordenadas e retorna observações e previsões.

## Funcionalidades

Rotas como `@app.get`, `Query` com limites e `response_model` descrevem os
contratos. A documentação interativa local normalmente está em `/docs`.

## Exemplo didático

```python
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/exemplo")
def exemplo(latitude: float = Query(ge=-90, le=90)):
    return {"latitude": latitude}
```

Salve como `exemplo.py` e use `uvicorn exemplo:app --host 127.0.0.1`;
`/exemplo?latitude=-19.9` retorna JSON. Interrompa com Ctrl+C.

## No projeto

Trecho de `prefect/prefect-workers/api/app.py`:

```python
@app.get("/v1/weather", response_model=WeatherSummary)
```

A rota real valida latitude e longitude e consulta o provedor; além da
validação do FastAPI, verifica números finitos e disponibilidade de dados.
Consulte [APIs meteorológicas](../api.md).
