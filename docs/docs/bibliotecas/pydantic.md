# Pydantic

## O que é e para que serve

Pydantic define e valida estruturas de dados usando anotações Python. A API
climática usa modelos para documentar e validar suas respostas.

## Funcionalidades

`BaseModel` define campos obrigatórios e opcionais; `SecretStr` reduz a
exposição acidental de segredos na representação textual.

## Exemplo didático

```python
from pydantic import BaseModel

class Clima(BaseModel):
    temperatura_c: float
    chuva_mm: float | None = None

dado = Clima(temperatura_c=23.5)
print(dado.model_dump())
```

O modelo confere os tipos definidos, mas não comprova a origem do dado.

## No projeto

Trecho de `prefect/prefect-workers/api/app.py`:

```python
class DailyRain(BaseModel):
    """Representa a precipitação observada ou prevista em um dia."""

    date: date
    precipitation_mm: float
    temperature_mean_c: float | None = None
```

A classe real também inclui extremos, vento e código meteorológico. O agente
usa `SecretStr` para passar a chave ao cliente; isso não substitui um cofre.
