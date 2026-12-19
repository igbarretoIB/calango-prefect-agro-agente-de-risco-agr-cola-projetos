# Pydantic

## O que é e para que serve

Pydantic define e valida estruturas de dados usando anotações Python. A API
climática usa modelos para documentar e validar suas respostas.

## Funcionalidades

`BaseModel` define campos obrigatórios e opcionais; `SecretStr` reduz a
exposição acidental de segredos na representação textual.
`model_validate` valida dados Python ou estruturas decodificadas; `model_dump`
gera uma representação para consumo posterior. `Field` permite definir
restrições de valores e descrições que aparecem no esquema OpenAPI.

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
    temperature_min_c: float | None = None
    temperature_max_c: float | None = None
    wind_speed_max_kmh: float | None = None
    weather_code: int | None = None
```

Pydantic transforma e valida as datas e números ao construir a resposta da
API. `None` é permitido somente nos campos marcados como opcionais; os campos
de data e precipitação são obrigatórios. A classe `WeatherSummary` agrega
essas linhas em listas de histórico e previsão. O agente também usa
`SecretStr` para reduzir exposição acidental da chave nos logs.

Validação rápida de uma resposta decodificada:

```python
resumo = WeatherSummary.model_validate(payload)
dados_json = resumo.model_dump(mode="json")
```

O modo JSON serializa tipos como datas para formatos transportáveis. Os
modelos da API continuam sendo a fonte do contrato; não descarte exceções de
validação em favor de payloads incompletos.

## APIs principais e saída

| API | Função |
|---|---|
| `BaseModel` | Declara campos e valida tipos na criação do modelo. |
| `model_validate(data)` | Valida um dicionário/objeto recebido. |
| `model_dump()` | Produz uma representação Python dos campos. |
| `model_dump(mode="json")` | Serializa valores como datas para tipos JSON. |
| `Field(...)` | Configura restrições, aliases e metadados de esquema. |
| `SecretStr` | Evita exibir diretamente um segredo em `repr`/logs usuais. |

Para o exemplo didático, `print(dado.model_dump())` produz
`{'temperatura_c': 23.5, 'chuva_mm': None}`. Campo obrigatório ausente ou
valor incompatível resulta em `ValidationError`; o endpoint do projeto
propaga uma resposta de validação HTTP em vez de aceitar um payload parcial.

## Exemplo de restrição e serialização

```python
from pydantic import BaseModel, Field

class Chuva(BaseModel):
    precipitacao_mm: float = Field(ge=0, description="Precipitação diária")

chuva = Chuva.model_validate({"precipitacao_mm": "2.5"})
print(chuva.precipitacao_mm, chuva.model_dump(mode="json"))
```

**Saída:**

```text
2.5 {'precipitacao_mm': 2.5}
```

Pydantic converte o número recebido como texto e rejeita valor negativo por
causa de `ge=0`. `model_dump(mode="json")` prepara os campos para transporte;
campos secretos devem usar `SecretStr` e ainda assim não devem ser incluídos
no payload sem necessidade.

## Validador de campo, restrições e esquema

`Field` pode definir `ge`, `le`, `min_length`, `max_length`, descrição e alias.
`field_validator` aplica uma regra de domínio adicional e deve devolver o
valor validado ou lançar `ValueError`. `model_json_schema()` gera o contrato
JSON Schema que pode alimentar documentação e integração. Conversões de tipo
do Pydantic não substituem a validação de domínio.

```python
from pydantic import BaseModel, Field, field_validator

class ChuvaDiaria(BaseModel):
    municipio: str = Field(min_length=1)
    precipitacao_mm: float = Field(ge=0, le=1000)

    @field_validator("municipio")
    @classmethod
    def normalizar_municipio(cls, valor: str) -> str:
        return valor.strip()

dado = ChuvaDiaria.model_validate(
    {"municipio": "  Exemplo  ", "precipitacao_mm": "12.5"}
)
print(dado.municipio, dado.precipitacao_mm)
```

```text
Exemplo 12.5
```

O valor numérico em texto é convertido para `float`, o nome é aparado e
valores negativos ou nome vazio causam `ValidationError`. Use `ValidationError`
para informar entrada inválida; não descarte silenciosamente os campos
rejeitados.

### Aliases, JSON e esquema

`model_dump()` retorna valores Python; `model_dump(mode="json")` prepara
valores compatíveis com JSON; `model_dump_json()` devolve texto JSON.
`Field(alias=...)` permite mapear nome externo para nome Python.
`model_validate_json()` valida uma string JSON, e `model_json_schema()` mostra
campos, tipos e restrições.

```python
class Estacao(BaseModel):
    codigo_ibge: int = Field(alias="code")
    temperatura_c: float

estacao = Estacao.model_validate({"code": 3106200, "temperatura_c": 24})
print(estacao.model_dump(), estacao.model_dump(by_alias=True))
print(estacao.model_dump_json())
```

Por padrão o dump usa nomes Python; `by_alias=True` usa `code`. A ordem e a
formatação do JSON podem variar, mas os campos e valores permanecem. Em
respostas FastAPI, modelos e campos também geram o schema OpenAPI.

### Modelos aninhados e listas

Um campo pode ser outro `BaseModel` ou uma lista de modelos, permitindo
validar a resposta de uma API por estrutura. Isso detecta tipo errado ou
campo obrigatório ausente; não verifica se a fonte externa é confiável nem
se o valor é agronomicamente plausível.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Pydantic: visão de API

Valida dados por classes BaseModel e tipos Python.

A conversão é diferente da validação de domínio. `Field(ge=0)` rejeita negativo. `model_dump(mode='json')` prepara tipos como data para JSON.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 A API usa `DailyRain` e `WeatherSummary` para validar latitude, datas e séries.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `BaseModel` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Field` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `SecretStr` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ValidationError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model_validate` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model_validate_json` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model_dump` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model_dump_json` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model_json_schema` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `field_validator` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `computed_field` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ConfigDict` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from pydantic import BaseModel,Field
class Rain(BaseModel): mm:float=Field(ge=0)
print(Rain(mm="2.5").model_dump())

```

Saída esperada:

```text
{'mm': 2.5}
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

print(version("pydantic"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
