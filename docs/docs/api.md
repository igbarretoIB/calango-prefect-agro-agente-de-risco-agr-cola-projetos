# APIs meteorológicas, FastAPI e OpenAPI

O pipeline integra **dois provedores meteorológicos independentes** e expõe
uma **API interna própria**. FastAPI é a framework Python usada para construir
essa API interna; OpenAPI é a especificação padronizada que descreve seus
endpoints, parâmetros e respostas.

| Componente | Papel no projeto | Autenticação |
|---|---|---|
| Open-Meteo Forecast API | Chuva e temperatura diárias, vento e temperatura atuais | O endpoint usado pelo projeto não recebe uma chave |
| OpenWeatherMap Current Weather API | Segunda leitura de temperatura atual para conferência | API key carregada de um Secret Block Prefect |
| API interna FastAPI | Valida a requisição, consulta o Open-Meteo e normaliza os dados | Sem chave; publicada localmente pelo Compose |
| OpenAPI | Descreve a API FastAPI para ferramentas e pessoas | Não é um provedor meteorológico nem um serviço separado |

> **Sobre “em paralelo”:** o flow consulta as duas fontes para cada município,
> mas, dentro da task `capturar_municipio`, a chamada ao Open-Meteo acontece
> antes da chamada ao OpenWeatherMap. O Prefect paraleliza as tasks de
> **municípios diferentes** usando `.submit()`. Não se deve interpretar isso
> como duas requisições simultâneas para o mesmo município.

## 1. Open-Meteo

Open-Meteo é um serviço meteorológico que oferece dados produzidos a partir de
modelos de previsão. Sua Forecast API pode fornecer condições atuais e séries
horárias/diárias, selecionando modelos disponíveis para a localização. A API
também permite configurar fuso, unidades, variáveis e janelas de previsão e
dados passados. Consulte a [documentação oficial da Forecast API](https://open-meteo.com/en/docs)
e a página [About Open-Meteo](https://open-meteo.com/en/about) para detalhes
atuais sobre cobertura, fontes e termos de uso.

### O que o provedor oferece

Além das variáveis de temperatura e precipitação usadas aqui, a Forecast API
documenta variáveis como umidade, sensação térmica, vento, nebulosidade,
pressão, neve, radiação, evapotranspiração e condições diárias. A disponibilidade
depende do modelo, localização e resolução. A documentação atual descreve
previsões de até 16 dias e permite solicitar condições atuais e séries horárias
e diárias; a janela disponível pode variar por endpoint/modelo. O catálogo do
serviço também possui APIs especializadas, por exemplo para qualidade do ar,
dados marinhos, climatologia, geocodificação e arquivos de previsão. Essas
outras APIs não são chamadas por este pipeline.

### Endpoint e parâmetros usados

O código da API interna envia uma requisição `GET` para:

```text
https://api.open-meteo.com/v1/forecast
```

Parâmetros configurados em `api/app.py`:

| Parâmetro | Valor no projeto | Função |
|---|---|---|
| `latitude`, `longitude` | Coordenadas da apólice ou do município cadastrado | Selecionam o ponto geográfico |
| `current` | `temperature_2m,wind_speed_10m` | Solicita temperatura e velocidade do vento atuais |
| `daily` | `precipitation_sum,temperature_2m_mean,wind_speed_10m_max` | Solicita chuva, temperatura média e vento máximo diários |
| `past_days` | `30` | Solicita a janela de dias passados fornecida pela Forecast API |
| `forecast_days` | `7` | Solicita sete dias de dados de previsão |
| `timezone` | `America/Sao_Paulo` | Faz as datas da série diária seguirem o calendário local |

O resultado `past_days` é a série passada fornecida pelo endpoint de previsão;
não é uma medição independente de uma estação local. A API interna seleciona
as 30 datas anteriores à referência e não inclui o próprio dia na soma
`rainfall_last_30d_mm`. Para a previsão, inclui a data de referência e os seis
dias seguintes.

Exemplo de chamada direta ao provedor, sem chave:

```powershell
Invoke-RestMethod "https://api.open-meteo.com/v1/forecast?latitude=-19.92&longitude=-43.94&current=temperature_2m&daily=precipitation_sum&past_days=30&forecast_days=7&timezone=America%2FSao_Paulo"
```

Essa chamada bruta serve para inspeção. O pipeline normalmente usa a API
interna, que valida e converte a resposta do provedor para o contrato local.

## 2. OpenWeatherMap

OpenWeatherMap oferece APIs de condições atuais, previsões horárias e diárias,
histórico meteorológico e outros conjuntos especializados. O catálogo e os
produtos podem mudar; consulte a [página oficial de APIs](https://openweathermap.org/api).
Este projeto usa somente a [Current Weather API](https://openweathermap.org/api/current),
que retorna condições atuais de uma coordenada em JSON.

### Criar e configurar uma chave OpenWeatherMap

1. Acesse o [cadastro oficial](https://home.openweathermap.org/users/sign_up),
   crie sua conta e conclua a confirmação solicitada pelo provedor.
2. Entre na conta e abra [API keys](https://home.openweathermap.org/api_keys).
   Use uma chave disponibilizada para sua conta ou gere outra nessa página.
   Confira o acesso à **Current Weather API**, os limites e eventuais custos
   do plano. A ativação da chave pode não ser imediata.
3. No Prefect Server que será usado pelo worker, abra **Blocks → Add Block →
   Secret → Create**. Em **Block Name**, informe exatamente
   `openweathermap-api-key`; no campo **Value**, insira a chave sem exibi-la
   em capturas. Salve o Block.
4. Confirme que o worker aponta para esse mesmo servidor Prefect. O flow usa
   `Secret.load("openweathermap-api-key").get()`; a variável `.env` do painel
   não configura automaticamente esse Block.
5. Em ambiente isolado e autorizado, execute uma coleta de teste e confira o
   estado das tasks. A coleta consulta provedores, grava snapshots e, se
   concluir, pode acionar a Automation de indenizações. Não execute esse
   teste no ambiente compartilhado sem autorização.

Em caso de HTTP `401`, confira o valor armazenado, a ativação e o acesso da
conta ao produto; `429` pode indicar limites do plano. Não copie para logs ou
mensagens a URL completa: a chave é enviada no parâmetro `appid`. Em caso de
exposição, rotacione a chave no provedor e atualize o Secret Block.
Consulte também as [instruções oficiais para API keys](https://openweathermap.org/appid).

### Endpoint e campos usados

```text
GET https://api.openweathermap.org/data/2.5/weather
```

O flow fornece `lat`, `lon`, `appid` e `units=metric`. A API key é carregada
do Secret Block Prefect chamado `openweathermap-api-key`; não é armazenada no
código, no `.env`, na imagem ou no CSV.

A resposta do provedor possui vários grupos de dados. O pipeline consome apenas:

| Caminho da resposta | Uso |
|---|---|
| `main.temp` | Temperatura atual em graus Celsius, pois `units=metric` foi solicitado |
| Status HTTP | O flow aceita somente HTTP `200` antes de interpretar o JSON |

O provedor também pode devolver sensação térmica, umidade, pressão, vento,
condições e ícones; esses campos não são utilizados pelas regras atuais.

Exemplo equivalente ao padrão usado pelo flow, mantendo a chave fora do código:

```python
import requests
from prefect.blocks.system import Secret

api_key = Secret.load("openweathermap-api-key").get()
response = requests.get(
    "https://api.openweathermap.org/data/2.5/weather",
    params={
        "lat": -19.92,
        "lon": -43.94,
        "appid": api_key,
        "units": "metric",
    },
    timeout=(5, 20),
)

if response.status_code != 200:
    raise RuntimeError(f"OpenWeatherMap respondeu HTTP {response.status_code}")

temperature_c = float(response.json()["main"]["temp"])
```

Não imprima `api_key`, `response.url`, os parâmetros da requisição ou a resposta
de erro completa: a chave é enviada no parâmetro `appid`. A função
`_fetch_openweather_temperature` retorna somente o status e uma mensagem
controlada em caso de falha.

## 3. Como os provedores são combinados

Para cada município, a task Prefect `capturar_municipio`:

1. solicita à API interna os dados Open-Meteo;
2. carrega a chave usando `Secret.load("openweathermap-api-key")`;
3. consulta a temperatura atual do OpenWeatherMap para as mesmas coordenadas;
4. valida que ambas as temperaturas são numéricas e finitas;
5. calcula a diferença absoluta entre as temperaturas;
6. marca o município como suspeito somente se a diferença for **estritamente
   maior que 3 °C**.

O Open-Meteo fornece as séries de chuva usadas pelas regras de apólice; o
OpenWeatherMap serve como uma fonte independente de comparação da temperatura.
Nenhum dos dois provedores substitui o outro no contrato atual.

Funções e integração efetivamente usadas:

| Função/recurso | Arquivo | Responsabilidade |
|---|---|---|
| `get_weather(...)` | `api/app.py` | Chama o endpoint Forecast do Open-Meteo e retorna o contrato local |
| `_finite_number(...)` | `api/app.py` | Valida os números do provedor antes de agregá-los |
| `capturar_municipio(...)` | `flows/clima.py` | Coordena as duas consultas e monta o resultado de um município |
| `Secret.load(...).get()` | `flows/clima.py` | Lê a chave do bloco Prefect sem gravá-la no código |
| `_fetch_openweather_temperature(...)` | `flows/clima.py` | Chama Current Weather e lê `main.temp` |
| `_finite_temperature(...)` | `flows/clima.py` | Rejeita temperaturas ausentes, inválidas ou não finitas |
| `temperature_is_suspicious(...)` | `flows/logic.py` | Compara as duas leituras usando o limite estrito de 3 °C |

As tasks têm duas tentativas de retry após a primeira execução, com intervalo
de 15 segundos (`retries=2`, `retry_delay_seconds=15`). Como o retry envolve a
task completa, uma falha no segundo provedor pode fazer a task consultar
novamente o primeiro. Falhas finais são registradas por município; o flow
persiste o resultado parcial e falha quando a taxa ultrapassa 20%.

## 4. API interna feita com FastAPI

FastAPI é uma framework Python para construir APIs HTTP com anotações de tipo.
No projeto, ela fornece a camada estável entre os flows e o Open-Meteo: valida
coordenadas, configura a consulta externa, verifica a estrutura recebida,
calcula os acumulados e devolve um JSON tipado.

### Endpoints locais

Com o serviço `openmeteo-api` ativo:

| Método e rota | Finalidade | Resultado |
|---|---|---|
| `GET /health` | Healthcheck simples, sem chamada a provedor | `{"status": "ok"}` |
| `GET /v1/weather` | Consulta e normaliza dados do Open-Meteo | Objeto `WeatherSummary` |
| `GET /docs` | Interface interativa Swagger UI gerada pelo FastAPI | Testar endpoints no navegador |
| `GET /redoc` | Interface alternativa de documentação | Consultar operações e schemas |
| `GET /openapi.json` | Documento OpenAPI serializado em JSON | Integração com ferramentas e geração de clientes |

No computador host, a API é publicada em `http://localhost:8000`. Entre
containers, os workers acessam `http://openmeteo-api:8000`.

### Parâmetros de `/v1/weather`

```text
GET /v1/weather?latitude=-19.92&longitude=-43.94
```

- `latitude`: obrigatório, número entre `-90` e `90`;
- `longitude`: obrigatório, número entre `-180` e `180`;
- `reference_date`: opcional, data `AAAA-MM-DD`; quando omitida, usa a data
  local de `America/Sao_Paulo`.

`reference_date` ancora a seleção e a validação das datas retornadas. A
requisição ao provedor continua usando `past_days=30` e `forecast_days=7`;
por isso, referências antigas ou muito distantes podem não corresponder à
janela que o endpoint entregou e resultar em `502`. Os cenários com datas
fixas dos testes usam respostas simuladas.

### Exemplo de chamada local

```powershell
Invoke-RestMethod http://localhost:8000/health
$weather = Invoke-RestMethod "http://localhost:8000/v1/weather?latitude=-19.92&longitude=-43.94"
$weather | ConvertTo-Json -Depth 5
```

Exemplo ilustrativo do contrato de resposta (as datas e os números variam com
a coordenada, a data e os dados do provedor):

```json
{
  "reference_date": "2026-12-13",
  "temperature_current_c": 22.5,
  "wind_speed_current_kmh": 12.0,
  "rainfall_last_30d_mm": 60.0,
  "rainfall_next_7d_mm": 3.5,
  "daily_history": [
    {"date": "2026-11-13", "precipitation_mm": 2.0, "temperature_mean_c": 21.0, "wind_speed_max_kmh": 15.0}
  ],
  "daily_forecast": [
    {"date": "2026-12-13", "precipitation_mm": 0.5, "temperature_mean_c": 23.0, "wind_speed_max_kmh": 18.0}
  ]
}
```

O exemplo abrevia as séries: no retorno real, `daily_history` tem 30 itens e
`daily_forecast` tem 7. Temperatura média e vento máximo diários, assim como
vento atual, podem ser `null` quando o provedor não os disponibiliza; séries
adicionais presentes com tamanho incompatível são rejeitadas.

### Modelos, validação e funções do código

O módulo `prefect/prefect-workers/api/app.py` usa os seguintes recursos:

| Código ou recurso | O que faz |
|---|---|
| `FastAPI(title=..., description=..., version=...)` | Cria a aplicação e fornece os metadados exibidos na documentação |
| `@app.get(..., tags=[...])` | Registra uma operação HTTP GET e organiza-a por categoria |
| `DailyRain(BaseModel)` | Define uma data, precipitação e valores opcionais diários de temperatura e vento |
| `WeatherSummary(BaseModel)` | Define o schema da resposta completa; é o `response_model` de `/v1/weather` |
| `Annotated[float, Query(ge=..., le=...)]` | Declara query params numéricos e impõe limites geográficos |
| `get_weather(...)` | Executa a consulta externa, filtra as janelas, soma a chuva e monta o modelo de resposta |
| `_finite_number(value, field)` | Rejeita valores não numéricos, infinitos ou inválidos |
| `HTTPException(status_code=..., detail=...)` | Retorna erros HTTP controlados em vez de uma resposta de sucesso incompleta |
| `requests.get(..., timeout=(5, 20))` | Faz a chamada HTTP externa com timeouts de conexão e leitura |
| `response.raise_for_status()` | Converte status HTTP de erro do Open-Meteo em exceção capturável |

O modelo Pydantic tipa e valida os campos de saída. FastAPI usa as anotações e
os modelos para construir o schema OpenAPI e a validação de entrada/saída.

### Códigos de resposta

| Status | Significado neste serviço |
|---|---|
| `200` | Consulta concluída e resposta conforme os modelos |
| `422` | Coordenada ausente, não numérica ou fora dos limites definidos |
| `502` | Provedor indisponível, JSON inválido, dados incompletos, valores inválidos ou janela diária incompatível |

O healthcheck `/health` verifica a disponibilidade do processo FastAPI; ele
não comprova que o provedor externo esteja respondendo. Para verificar a
integração, consulte `/v1/weather`.

## 5. FastAPI e OpenAPI: conceitos e uso

**OpenAPI** (OpenAPI Specification, OAS) é um padrão independente de linguagem
para descrever interfaces HTTP: rotas, métodos, parâmetros, schemas, respostas,
autenticação e erros. Ele não é uma API de clima e não exige que o projeto
escreva um arquivo YAML manualmente.

**FastAPI** é a biblioteca Python que implementa a aplicação e gera seu
documento OpenAPI a partir das rotas, tipos, modelos Pydantic e metadados
declarados no código. Isso permite:

- manter contrato e implementação próximos;
- validar parâmetros e serializar respostas;
- mostrar operações interativas no Swagger UI;
- gerar documentação alternativa no ReDoc;
- permitir que ferramentas leiam o JSON e gerem clientes ou validem integrações.

### Endpoints OpenAPI do projeto

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
  — permite explorar `GET /health` e `GET /v1/weather` e enviar consultas de
  teste pelo navegador.
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
  — apresenta uma referência navegável do contrato.
- **Documento OpenAPI JSON:** [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)
  — pode ser baixado ou consumido por ferramentas compatíveis.

Exemplo para ler parte do documento com Python:

```python
import requests

schema = requests.get("http://localhost:8000/openapi.json", timeout=5).json()
print(schema["info"]["title"])
print(schema["paths"]["/v1/weather"]["get"]["parameters"])
```

Esse exemplo lê somente o contrato local; não consulta Open-Meteo nem
OpenWeatherMap. Para acessar o documento, o container da API precisa estar
ativo.

## 6. Erros, retries e segurança

- A API interna converte falhas de conexão e respostas inválidas do Open-Meteo
  em `502` com mensagens controladas.
- Ela confirma o tamanho das séries e que as 30 datas históricas e as 7 de
  previsão são exatamente as esperadas, sem duplicatas; ordena os resultados.
- O flow valida temperaturas finitas e transforma falhas definitivas de um
  provedor em falha daquela task/município; os retries são aplicados pelo
  Prefect.
- A chave do OpenWeatherMap existe no Secret Block do Prefect e só é lida pelo
  worker. Nunca a inclua em comandos, Markdown, `.env`, logs, screenshots ou
  exemplos copiáveis.
- A API interna não recebe nem encaminha a chave do OpenWeatherMap.
- A porta `8000` é publicada em `127.0.0.1`; mantenha a configuração de
  loopback se a API não precisar ficar acessível na rede local.

## Referências oficiais

- [Open-Meteo Forecast API](https://open-meteo.com/en/docs)
- [Open-Meteo — About](https://open-meteo.com/en/about)
- [OpenWeatherMap Current Weather API](https://openweathermap.org/api/current)
- [Catálogo de APIs OpenWeatherMap](https://openweathermap.org/api)
- [FastAPI — Features](https://fastapi.tiangolo.com/features/)
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)

## Referência de implementação gerada das docstrings

As assinaturas, modelos, docstrings Google e fontes dos endpoints FastAPI são
gerados diretamente do código em [Código e docstrings](codigo.md#api-fastapi).
