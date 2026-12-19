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

Assinatura parcial de `get_weather`, em `prefect/prefect-workers/api/app.py`;
`...` representa o restante do corpo do endpoint:

```python
@app.get("/v1/weather", response_model=WeatherSummary, tags=["Clima"])
def get_weather(
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
    reference_date: date | None = None,
) -> WeatherSummary:
    ...
```

Esse trecho é de `prefect/prefect-workers/api/app.py`. O decorador publica a
rota e define o modelo de resposta; `Query` limita coordenadas aos intervalos
geográficos permitidos. O corpo consulta o Open-Meteo, valida números e
alinhamento das séries e retorna `WeatherSummary`. Consulte
[APIs meteorológicas](../api.md).

Uma resposta tipada documenta também o formato de saída:

```python
@app.get("/health", tags=["Operação"])
def health() -> dict[str, str]:
    return {"status": "ok"}
```

Esse endpoint real confirma que o processo da API responde, sem consultar o
provedor meteorológico. O contrato de saída da rota `/v1/weather` é validado
por `WeatherSummary`. Use `/docs` apenas em serviços de desenvolvimento ou
ambientes cuja exposição esteja autorizada.

## Recursos principais e respostas

| API | Efeito |
|---|---|
| `FastAPI(title=...)` | Cria a aplicação ASGI e metadados OpenAPI. |
| `@app.get(path)` | Registra uma rota HTTP GET. |
| `Query(ge=..., le=...)` | Valida limites numéricos de parâmetros. |
| `response_model=Model` | Valida e documenta o formato da resposta. |
| `HTTPException(status_code, detail)` | Retorna falha HTTP com detalhe controlado. |
| `/docs` | Interface OpenAPI interativa quando habilitada no servidor. |

O exemplo `/exemplo?latitude=-19.9` retorna status `200` e
`{"latitude": -19.9}`. Um valor fora do intervalo `[-90, 90]` é rejeitado
com `422` antes de entrar na função. No projeto, `/health` retorna
`{"status": "ok"}` e não depende da API Open-Meteo.

## Validação, status e documentação

Um endpoint típico combina três decisões distintas: o decorador escolhe
método/caminho, os tipos e `Query` validam parâmetros, e `response_model`
valida o resultado antes de serializá-lo.

```python
from fastapi import FastAPI, HTTPException, Query

app = FastAPI()

@app.get("/amostra")
def amostra(indice: int = Query(ge=0, le=10)):
    if indice == 0:
        raise HTTPException(status_code=404, detail="Amostra não encontrada")
    return {"indice": indice}
```

`GET /amostra?indice=3` retorna `200` e `{"indice": 3}`; índice `11`
retorna `422`, e índice `0` retorna `404` com detalhe controlado. Em
desenvolvimento, `/docs` expõe o esquema OpenAPI interativo; mantenha a
exposição restrita em ambientes operacionais.

## Dependências, cabeçalhos e respostas

`Depends` injeta uma dependência validada na função de rota; pode compartilhar
recursos como sessão de banco, desde que o ciclo de vida seja fechado. `Path`
e `Query` validam parâmetros; `Header` lê cabeçalhos. `status_code` define
status de sucesso, enquanto `HTTPException` encerra a rota com erro
intencional. `response_model` valida e filtra a resposta conforme o contrato.

```python
from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

def exigir_cliente(x_client: str | None = Header(default=None)) -> str:
    if not x_client:
        raise HTTPException(status_code=401, detail="Cabeçalho obrigatório")
    return x_client

@app.get("/saudacao")
def saudacao(cliente: str = Depends(exigir_cliente)):
    return {"cliente": cliente}
```

Com `X-Client: painel`, a rota responde `{"cliente": "painel"}`; sem o
cabeçalho, FastAPI devolve status `401`. O exemplo é didático, não um sistema
de autenticação. Não confie em cabeçalho fornecido pelo cliente como prova
de identidade sem validar credenciais.

### Cliente de teste e validação de payload

`fastapi.testclient.TestClient` permite testar rotas sem iniciar o servidor
Uvicorn. A validação de tipos e modelos ocorre durante a requisição e erros
de parâmetros são retornados como status `422`.

```python
from fastapi.testclient import TestClient

cliente = TestClient(app)
resposta = cliente.get("/saudacao", headers={"X-Client": "painel"})
print(resposta.status_code, resposta.json())
```

```text
200 {'cliente': 'painel'}
```

Use cliente de teste para contratos e status; testes que envolvem rede,
dependências reais ou lifecycle da aplicação precisam configurar esses
recursos explicitamente. `/openapi.json` contém o schema gerado e `/docs`
apresenta a interface interativa quando habilitada.

## Referência ampliada das principais APIs: referência prática por biblioteca

## FastAPI: visão de API

Constrói APIs HTTP assíncronas/síncronas com validação Pydantic e OpenAPI.

Rotas podem validar query/path/body e filtrar resposta por `response_model`. Falhas usam `HTTPException` ou `422` automático. `/docs` e `/openapi.json` são ferramentas de desenvolvimento.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `/v1/weather` usa `Annotated[float, Query(...)]`, Pydantic e `/health` responde OK.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `FastAPI` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `APIRouter` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Depends` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Query` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Path` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Header` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `HTTPException` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `status_code` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `response_model` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BackgroundTasks` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `UploadFile` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `WebSocket` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `TestClient` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `openapi` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from fastapi import FastAPI,Query
app=FastAPI()
@app.get("/lat")
def lat(value:float=Query(ge=-90,le=90)): return {"value":value}

```

Saída esperada:

```text
GET /lat?value=-19.9 -> 200 {'value': -19.9}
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

print(version("fastapi"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
