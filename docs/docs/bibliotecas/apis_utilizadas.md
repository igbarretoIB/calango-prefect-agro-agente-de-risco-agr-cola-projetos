# APIs e funções das bibliotecas utilizadas

Este catálogo liga as bibliotecas do projeto às funções, classes, métodos e
comandos que realmente aparecem no Calango Agro. Ele complementa os guias
individuais com exemplos ligados ao código e à configuração do repositório.

**Escopo:** documenta as APIs usadas diretamente pela aplicação, pelos testes
e pelo site de documentação. Não é uma reprodução nem um inventário de todas
as APIs que cada biblioteca oferece. Os exemplos marcados como sintéticos
servem para explicar uma chamada; os trechos reais indicam o arquivo de
origem. Dependências transitivas não importadas diretamente não ganham uma
seção própria.

## Mapa dos módulos de código

| O que você quer localizar | Referência |
|---|---|
| Layout Dash, callbacks, filtros e mapas | [`dashboard.app`](../codigo.md#modulo-dashboard-app) |
| Contexto de clima e desvios | [`dashboard.servicos`](../codigo.md#modulo-dashboard-servicos) |
| Orquestração do relatório | [`dashboard.fluxo_relatorio`](../codigo.md#modulo-dashboard-fluxo-relatorio) |
| HTML, tabelas, Markdown e PDF | [`dashboard.relatorio`](../codigo.md#modulo-dashboard-relatorio) |
| Catálogo completo dos módulos do painel | [Código, módulos e docstrings](../codigo.md#modulos-dash-pdf) |
| Construção do relatório, do snapshot ao PDF | [Geração detalhada do relatório PDF](../relatorio_pdf.md) |

Na página de módulos, `mkdocstrings` extrai as assinaturas, docstrings Google
e código-fonte dos módulos. Os links acima levam diretamente aos módulos
Dash e PDF, que estavam antes agrupados no meio da referência geral.

## 1. Interface, visualização e mapas

### Dash

**APIs usadas:** `Dash`, `app.layout`, `app.callback`, `Input`, `State`,
`Output`, `html`, `dcc`, `ctx.triggered_prop_ids`, `no_update`,
`dcc.send_bytes` e os componentes `Dropdown`, `Store`, `Graph`, `Loading`,
`RadioItems`, `Textarea` e `Download`.

Trecho real do callback de atualização, em `dashboard/app.py`:

```python
@app.callback(
    Output("dados", "children"),
    Output("contexto", "data"),
    Output("contexto-relatorio", "data"),
    Input("filtro-cidade", "value"),
    Input("filtro-cultura", "value"),
    Input("atualizar", "n_clicks"),
    Input("cadastro-versao", "data"),
)
def atualizar(codigo, cultura, _clicks, _versao):
    ...
```

`Input` dispara a função; `State` lê um valor sem dispará-la; `Output`
identifica propriedades de destino. Em uma chamada real, a função devolve uma
tupla na ordem dos três `Output`s. `dcc.Store` retém valores na aba, não no
banco. `no_update` preserva uma saída; `ctx.triggered_prop_ids` distingue
qual evento foi acionado; `dcc.send_bytes` envia o PDF ao navegador.

**Saída visual:** alterar município ou cultura atualiza cartões, desvios,
alertas, mapa, gráficos e tabelas; ao clicar em “Gerar relatório PDF”, o
navegador recebe `relatorio-calango-agro.pdf`.

Para a tabela de todos os componentes e callbacks, veja o
[capítulo Dash](../dashboard.md) e o
[guia de Dash](dash.md).

**Resultado reproduzível:** após uma seleção válida, o callback retorna
`(conteudo, contexto, token_assinado)`; a página mostra os componentes, os
Stores recebem o novo contexto e o botão de download produz
`relatorio-calango-agro.pdf`.

### dash-iconify

**API usada:** `DashIconify(icon=..., width=...)`, encapsulada pelo helper
`icone` de `dashboard/app.py`.

```python
def icone(nome: str, tamanho: int = 18):
    return DashIconify(
        icon=f"{ICONE}{nome}",
        width=tamanho,
        className="ui-icon",
        **{"aria-hidden": "true"},
    )
```

O nome seleciona o ícone no conjunto configurado; `width` altera seu tamanho.
O ícone é decorativo (`aria-hidden`) porque o botão também possui texto
legível. O retorno é um componente Dash, que pode ser filho de `html.Button`
ou `html.H2`.

**Resultado:** o callback/layout recebe um componente Iconify que renderiza
um SVG decorativo no navegador; o ícone não substitui o texto acessível do
botão.

### Plotly

**APIs usadas:** `go.Figure`, `go.Bar`, `go.Scatter`, `go.Scattermap`,
`add_bar`, `add_scatter`, `add_trace`, `update_layout`, `to_json` e
`plotly.offline.get_plotlyjs`.

Trecho de `grafico_clima`, em `dashboard/app.py`:

```python
figure = go.Figure()
figure.add_bar(
    name="Chuva Histórico",
    x=[day["date"] for day in days],
    y=[day["precipitation_mm"] for day in days],
)
figure.add_scatter(
    name="Temperatura média Histórico",
    x=[day["date"] for day in days],
    y=[day.get("temperature_mean_c") for day in days],
    mode="lines+markers",
    yaxis="y2",
)
figure.update_layout(
    yaxis={"title": "Chuva (mm/dia)"},
    yaxis2={"title": "Temperatura (°C)", "overlaying": "y", "side": "right"},
)
```

Uma figura contém traces; neste caso, barras de chuva e uma linha de
temperatura em eixo secundário. Os valores ausentes permanecem ausentes, não
são convertidos em zero. O PDF serializa cada figura por `to_json()` e
desenha os traces com `Plotly.newPlot`. Para dados e configuração reais,
consulte [`grafico_clima`](../codigo.md#modulo-dashboard-app).

**Saída didática verificável:** para uma barra com `x=[2023, 2024]` e
`y=[3000, 3200]`, a inspeção dos dados da figura mostra `bar`,
`[2023, 2024]` e `[3000, 3200]`. O exemplo completo com saídas está em
[Plotly](plotly.md).

### Folium

**APIs usadas:** `folium.Map`, `TileLayer`, `GeoJson`, `Marker`, `Popup`,
`Icon` e `get_root().render()`.

Trecho de `mapa_nasa_html`, em `dashboard/app.py`:

```python
mapa = folium.Map(
    location=[latitude, longitude],
    zoom_start=12,
    tiles=None,
    control_scale=True,
)
folium.GeoJson(data=limite.__geo_interface__).add_to(mapa)
folium.Marker(
    [latitude, longitude],
    tooltip=escape(nome),
    popup=folium.Popup("Centroide municipal", max_width=300),
    icon=folium.Icon(color="green", icon="info-sign"),
).add_to(mapa)
documento_html = mapa.get_root().render()
```

Folium monta uma página HTML com controles Leaflet; Dash coloca esse documento
em `html.Iframe`. O mapa satélite usa um mosaico Blue Marble histórico da
NASA. Essa camada não é uma figura Plotly nem uma imagem atual da lavoura.

**Saída:** `documento_html` é uma string HTML com o mapa Leaflet, controles,
marcador e limite municipal; o Dash a mostra em um `html.Iframe`.

### Branca

**APIs usadas:** `Element`, `MacroElement` e `Template`, de
`branca.element`. Branca permite inserir elementos e JavaScript na árvore
HTML criada pelo Folium.

Trecho adaptado de `mapa_nasa_html`:

```python
aviso = MacroElement()
aviso._template = Template("""
{% macro script(this, kwargs) %}
document.getElementById("falha-imagem").remove();
{% endmacro %}
""")
mapa.add_child(aviso)
```

O `Element` é usado no projeto para colocar o aviso inicial de carregamento;
`MacroElement`/`Template` adicionam o script que remove esse aviso e exibe uma
mensagem se os tiles falharem.

**Saída:** o HTML final do Folium contém o script e os elementos que Branca
acrescentou; no browser, o aviso de carregamento some após o evento definido.

## 2. Geografia, planilhas e banco

### geobr

**API usada:** `geobr.read_municipality(code_muni=..., year=2020,
simplified=True)`, em `src/municipios.py`.

```python
geometria = geobr.read_municipality(
    code_muni=uf,
    year=2020,
    simplified=True,
)
cidade = geometria.loc[geometria["code_muni"].astype(int) == codigo_ibge]
```

O resultado é uma tabela geográfica; o código local filtra o código IBGE,
rejeita geometrias ausentes/vazias e reprojeta para `EPSG:5880` antes de
calcular um ponto ou centroide. A função é guardada em cache para evitar
baixar/reprocessar a mesma malha várias vezes.

**Resultado:** a função devolve um `GeoDataFrame` de municípios; depois do
filtro pelo código IBGE, o aplicativo usa uma geometria municipal válida.
Sem geometria compatível, o cadastro não grava coordenadas inventadas.

### GeoPandas

**APIs usadas:** o GeoDataFrame devolvido por `geobr` fornece `.loc`,
`.geometry`, `.to_crs()` e operações geométricas usadas em
`src/municipios.py`. Os testes também importam `geopandas` como `gpd` para
criar malhas sintéticas.

```python
malha = gpd.GeoDataFrame(
    {"code_muni": [1]},
    geometry=[Polygon([(0, 0), (1, 0), (1, 1), (0, 0)])],
    crs="EPSG:4326",
)
projetada = malha.to_crs("EPSG:5880")
```

No aplicativo, reprojetar antes de operações métricas evita calcular
geometria em graus de longitude/latitude. O exemplo de teste usa polígono
fictício; as malhas de produção vêm do geobr.

**Saída verificável:** `projetada.crs.to_string()` devolve
`"EPSG:5880"`. Nesse CRS projetado, a geometria pode ser tratada em unidades
métricas; coordenadas originais em EPSG:4326 estão em graus.

### pyproj

**API usada nos testes:** `Transformer.from_crs(...,
always_xy=True).transform`, em `src/test_municipios_indicadores.py`.

```python
transformador = Transformer.from_crs(
    "EPSG:4326", "EPSG:5880", always_xy=True
)
x, y = transformador.transform(longitude, latitude)
```

`always_xy=True` fixa a ordem de entrada como longitude, latitude. Os testes
usam a transformação para construir coordenadas de geometria conhecida e
comparar resultados sem depender de um município real.

**Saída:** `transformador.transform(longitude, latitude)` retorna um par
numérico `(x, y)` no CRS de destino; com `always_xy=True`, a entrada continua
sendo longitude primeiro e latitude depois.

### Shapely

**APIs usadas:** `Polygon`, `MultiPolygon`, `.representative_point()`,
`.centroid`, `.is_empty` e `.__geo_interface__`. A verificação `.isna()` é
feita na GeoSeries do GeoPandas, antes das operações Shapely.

```python
poligono = Polygon(coordenadas)
ponto_interno = poligono.representative_point()
centroide = poligono.centroid
```

O ponto representativo fica dentro do polígono; um centroide pode cair fora
de polígonos côncavos. O painel usa o ponto representativo como coordenada
cadastrada e calcula o centroide separadamente para a visualização do mapa.
`Polygon`/`MultiPolygon` são validados antes de renderizar o limite.

**Saída demonstrativa:** para um quadrado de `(0, 0)` a `(2, 2)`, a área é
`4.0`, o centroide é `(1.0, 1.0)` e o ponto representativo fica dentro do
polígono.

### openpyxl

**APIs usadas:** `load_workbook`, `workbook` iterável, `sheet.iter_rows`,
`values_only=True` e `workbook.close()`, em `src/dataset.py`.

```python
workbook = load_workbook(path, read_only=True, data_only=True)
try:
    for sheet in workbook:
        rows = sheet.iter_rows(values_only=True)
        header = [next(rows) for _ in range(5)]
        for row in rows:
            ...
finally:
    workbook.close()
```

`read_only=True` reduz memória para planilhas de leitura; `data_only=True`
retorna o valor calculado salvo em células com fórmulas. O código interpreta
abas de 2023, 2024 e 2025, valida cabeçalhos, converte células ausentes e
associa a unidade do rendimento.

**Saída:** cada `row` é uma tupla de valores de célula; os valores são
validados e transformados em registros de produtividade. O resultado depende
do conteúdo real do arquivo Excel.

### sqlite3

**APIs usadas:** `sqlite3.connect`, `Connection.execute`,
`executemany`, `executescript`, `fetchone`, `fetchall`, transação via
`with connection` e `sqlite3.Row`.

```python
connection = sqlite3.connect(database, timeout=10)
connection.row_factory = sqlite3.Row
with connection:
    connection.execute(
        "INSERT INTO cadastro_municipios (codigo_ibge, latitude, longitude) "
        "VALUES (?, ?, ?)",
        (codigo, latitude, longitude),
    )
connection.close()
```

Os `?` parametrizam valores, evitando montar SQL com entrada concatenada.
`sqlite3.Row` permite acesso por nome de coluna; o bloco `with connection`
confirma a transação em sucesso e reverte alterações se houver exceção.
O projeto não requer um servidor SQL separado.

**Saída:** após o bloco `with connection` concluir, a linha é confirmada; se
uma exceção ocorrer antes do fim do bloco, a transação é desfeita. As consultas
de leitura retornam `sqlite3.Row`, acessível por nome como
`row["codigo_ibge"]`.

## 3. HTTP, validação e configuração

### Requests

**APIs usadas:** `requests.get`, `params`, `timeout`,
`Response.raise_for_status()` e `Response.json()`.

Trecho real de `consultar_clima`, em `dashboard/servicos.py`:

```python
response = requests.get(
    f"{api_url.rstrip('/')}/v1/weather",
    params={"latitude": cidade.latitude, "longitude": cidade.longitude},
    timeout=(5, 35),
)
response.raise_for_status()
payload = response.json()
```

`params` codifica a query string, `timeout` limita conexão/leitura,
`raise_for_status()` transforma resposta HTTP de erro em exceção e `json()`
decodifica o corpo. O serviço confirma ainda que o resultado é um objeto.

**Resultado:** em sucesso, `payload` é um dicionário JSON validado pelo
serviço. Timeout, erro HTTP ou resposta JSON inválida são tratados como falha
da consulta e não como dados meteorológicos vazios.

### HTTPX

**Uso no painel:** captura de `httpx.HTTPError` quando a geração do relatório
ou a conexão com Prefect falha; os testes usam tipos HTTPX para simular
falhas de rede.

```python
try:
    pdf = executar_fluxo(snapshot, figuras)
except httpx.HTTPError:
    logger.error("Falha HTTP ao gerar relatório")
    return no_update, "Falha ao conectar ao Prefect. Verifique o servidor."
```

O bloco de tratamento exibe uma mensagem controlada. Não substitui o
tratamento de erro da chamada HTTP nem transforma falha em um PDF vazio.

**Saída em falha:** o usuário recebe
`Falha ao conectar ao Prefect. Verifique o servidor.`; o PDF não é baixado.

### ItsDangerous

**APIs usadas:** `URLSafeSerializer.dumps`, `URLSafeSerializer.loads` e
`BadSignature`, em `dashboard/app.py`.

```python
token = assinador.dumps(snapshot)
snapshot_validado = assinador.loads(token)
```

`dumps` serializa e assina o recorte; `loads` verifica a assinatura ao
recuperar o conteúdo. `BadSignature` é tratado como token expirado/inválido.
A assinatura protege integridade, não confidencialidade: o token não é
criptografia.

**Saída de uma verificação válida:** `snapshot_validado` volta a ser o
dicionário assinado. Se o conteúdo ou a assinatura forem alterados,
`loads` levanta `BadSignature`.

### python-dotenv

**API usada:** `load_dotenv`, no início do painel e nos scripts de
diagnóstico.

```python
load_dotenv(ROOT / ".env", override=False)
```

O arquivo `.env` popula variáveis de ambiente que ainda não foram definidas.
`override=False` evita substituir valores existentes no processo. O arquivo
deve permanecer local e fora do controle de versão.

**Saída:** `load_dotenv` retorna `True` se encontrou/carregou um arquivo e
`False` se não carregou nenhum; as variáveis já presentes no processo
permanecem prioritárias com `override=False`.

### Pydantic

**APIs usadas:** `BaseModel` e validação de campos nos modelos da API.

```python
class DailyRain(BaseModel):
    date: date
    precipitation_mm: float
    temperature_mean_c: float | None = None
    wind_speed_max_kmh: float | None = None
```

Ao criar `DailyRain`, Pydantic verifica e normaliza os tipos declarados. Os
modelos `DailyRain` e `WeatherSummary` definem o contrato JSON do endpoint,
incluindo listas de histórico e previsão.

**Saída ilustrativa:** `DailyRain(date="2025-01-01", precipitation_mm=2)`
normaliza a data para `date(2025, 1, 1)`; um valor incompatível gera erro de
validação antes de formar a resposta da API.

### FastAPI

**APIs usadas:** `FastAPI`, `@app.get`, `Query`, `HTTPException` e
`response_model`.

```python
app = FastAPI(title="Calango Agro - API meteorológica")

@app.get("/v1/weather", response_model=WeatherSummary)
def get_weather(
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
    reference_date: date | None = None,
):
    ...
```

FastAPI valida os limites de coordenadas, converte parâmetros HTTP e valida
a resposta com `WeatherSummary`. `HTTPException(status_code=502, detail=...)`
comunica ao cliente falhas do provedor sem devolver conteúdo malformado.

**Resposta HTTP:** coordenadas válidas e dados disponíveis produzem `200`
com JSON conforme `WeatherSummary`; latitude/longitude fora dos limites são
rejeitadas como erro de validação `422`.

### Uvicorn

**Uso:** servidor ASGI da API, invocado pelo taskipy:

```powershell
uv run task api
```

O task `api` expande para `uvicorn api.app:app --app-dir
prefect\prefect-workers --host 127.0.0.1 --port 8000`. `api.app:app` aponta
para o objeto FastAPI; `--app-dir` inclui o pacote do worker no caminho de
importação. O host limita o serviço ao loopback local.

**Saída esperada ao iniciar:** `Uvicorn running on http://127.0.0.1:8000`.
O terminal permanece ativo enquanto atende requisições; `Ctrl+C` encerra o
servidor.

## 4. Agente e rastreamento

### LangChain

**APIs usadas:** `create_agent` e `agent.invoke`.

```python
agent = create_agent(
    model=model,
    tools=[consultar_dados_selecionados],
    system_prompt=f"{SYSTEM}\nContexto disponivel: {dados}",
)
result = agent.invoke(
    {"messages": [*messages, {"role": "user", "content": question}]},
    config={"recursion_limit": 8, "run_name": f"calango-agro-{origem}"},
)
```

`create_agent` liga modelo, ferramenta e instruções; `invoke` passa as
mensagens e executa a interação. O agente de relatório recebe o contexto
selecionado, não busca outra cidade nem consulta SQL. `recursion_limit`
limita os passos e `run_name` identifica o trace.

**Resultado:** `agent.invoke` devolve um estado da conversa com mensagens;
quando o modelo usa uma ferramenta, a chamada e seu resultado aparecem no
histórico antes da resposta final. O texto depende do modelo e do contexto.

### LangChain Core

**API usada:** `@tool`, que transforma uma função Python em ferramenta
disponível ao agente.

```python
@tool
def consultar_dados_selecionados() -> str:
    """Retorna o clima e as referencias da cidade selecionada."""
    return dados_json
```

A descrição e a assinatura ajudam o modelo a decidir como chamar a
ferramenta; não são controle de autorização. A ferramenta é criada dentro de
`responder` e retorna somente o contexto já carregado pelo painel.

**Saída sintética:** uma chamada válida à ferramenta retorna o JSON do
contexto selecionado (cidade, clima, cultura e referências estaduais), não uma
consulta nova ao banco.

### langchain-groq

**API usada:** `ChatGroq`, adaptador do chat Groq para a interface de modelo
LangChain.

```python
model = ChatGroq(
    model=os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b",
    api_key=SecretStr(api_key),
    temperature=0,
    timeout=30,
    max_retries=1,
)
```

`model` escolhe o modelo do provedor, `temperature` controla variação,
`timeout` limita a chamada e `max_retries` limita tentativas. Temperatura zero
não garante resposta correta ou determinística; a análise requer revisão.

**Resultado:** o adaptador fornece um objeto de modelo LangChain; quando
`invoke` é chamado, a resposta é um `AIMessage`. A chamada real depende da
chave, do modelo habilitado e da disponibilidade do serviço Groq.

### SDK Groq

**APIs usadas diretamente:** classes de exceção `GroqError` e
`NotFoundError`. O cliente de modelo é criado por `ChatGroq`, não por um
segundo cliente SDK no painel.

```python
try:
    resposta = responder(pergunta, contexto)
except NotFoundError:
    mensagem = "Verifique GROQ_MODEL e o acesso da conta."
except GroqError:
    mensagem = "Não foi possível consultar a Groq."
```

O painel distingue modelo/endpoint não encontrado de outras falhas da API.
Não exibe chave, prompt ou resposta no log desse bloco.

**Saídas de erro:** `NotFoundError` orienta verificar `GROQ_MODEL` e acesso;
outros `GroqError` mostram `Não foi possível consultar a Groq.`.

### LangSmith

**APIs usadas:** `Client`, `tracing_context`, `agent_address` e `RunTree`.
`traceable` e `get_tracing_context` aparecem nos testes de integração.

```python
with tracing_context(
    enabled=rastreamento_ativo,
    project_name=projeto if destino is None else None,
    address=destino,
    tags=["calango-agro", origem],
    client=client,
):
    result = agent.invoke(messages, config={"run_name": nome})
```

O contexto habilita/desabilita rastreamento e marca projeto, endereço e tags.
Com `LANGSMITH_TRACING` desligado não é criada uma chamada ao serviço; quando
ligado, contexto e mensagens do agente podem constar no trace. O guia de
[LangSmith](langsmith.md) explica a configuração e as saídas.

Para operações locais, `RunTree` é usado pelo context manager
`rastrear_operacao`:

```python
with rastrear_operacao("seguro", entradas={"pergunta": pergunta}) as trace:
    ...
    if trace is not None:
        trace.outputs = {"resposta": resposta}
```

**Resultado observável:** com tracing ativo, a execução aparece no projeto
LangSmith com nome e tags configurados; desligado, não há envio do trace ao
serviço remoto. A saída da operação inclui a resposta; em falha, o trace
registra apenas a mensagem genérica configurada no context manager.

## 5. Orquestração

### Prefect

**APIs usadas:** `@flow`, `@task`, `NO_CACHE`, `temporary_settings`,
`get_run_logger`, `Secret` e `.submit()` em flows de coleta.

```python
@task(name="redigir-analise-do-agente", persist_result=False, cache_policy=NO_CACHE)
def redigir_analise(contexto: dict) -> str:
    return responder(INSTRUCAO, contexto, origem="relatorio")

@flow(name="gerar-relatorio-agroclimatico", persist_result=False)
def fluxo_relatorio(identificador: str) -> bytes:
    snapshot, figuras = recuperar_dados(identificador)
    analise = redigir_analise(snapshot["contexto"])
    return gerar_documento(snapshot, analise, figuras)
```

`@flow` define a execução de nível superior; `@task` nomeia uma etapa.
`NO_CACHE` evita reaproveitar um resultado anterior e `persist_result=False`
evita persistir o retorno da task como resultado Prefect. A invocação direta
do relatório acontece no processo do painel; consulte
[Flows Prefect](prefect.md) para detalhes de estados, workers e deployments.

Os outros pontos de integração Prefect do repositório incluem:

| API | Utilização |
|---|---|
| `flow.from_source(...).deploy(...)` | Registra um flow como deployment no work pool. |
| `CronSchedule(...)` | Define o horário local de uma coleta agendada. |
| `get_client(sync_client=True)` | Consulta a API Prefect para ler Automations existentes. |
| `Automation`, `EventTrigger`, `RunDeployment` | Disparam o deployment de processamento após a coleta concluir. |
| `Secret.load(...).get()` | Obtém um Secret Block configurado no Prefect worker. |
| `get_run_logger()` | Emite logs associados à execução do flow/task. |
| `task.submit(...)` | Agenda tarefas de coleta e permite reunir os resultados depois. |
| `temporary_settings(...)` | Aplica temporariamente a URL Prefect ao flow de cadastro. |

Exemplo adaptado de `prefect/prefect-workers/deploy.py`:

```python
deployment_id = flow.from_source(
    source=str(Path(__file__).parent),
    entrypoint="flows/clima.py:coletar_dados_climaticos",
).deploy(
    name="coleta-climatica-diaria",
    work_pool_name="encontro-05",
    schedules=[CronSchedule(cron="0 6 * * *", timezone="America/Sao_Paulo")],
)
```

`deploy` devolve o identificador do deployment; o worker do work pool o
executa no horário agendado. A task de coleta usa `.submit(...)` para
submeter trabalho por município e acompanha os futures antes de persistir
snapshots.

Trecho real simplificado do registro de Automation em
`prefect/prefect-workers/deploy.py`:

```python
automation = Automation(
    name=AUTOMATION_NAME,
    trigger=EventTrigger(
        expect={"prefect.flow-run.Completed"},
        match_related=ResourceSpecification(
            {
                "prefect.resource.role": "flow",
                "prefect.resource.name": "coletar-dados-climaticos",
            }
        ),
        posture=Posture.Reactive,
        threshold=1,
        within=timedelta(0),
    ),
    actions=[
        RunDeployment(
            source="selected",
            deployment_id=indemnity_deployment_id,
            parameters={"referencia": {"template": "{{ flow_run.start_time }}", "__prefect_kind": "jinja"}},
        )
    ],
)
with get_client(sync_client=True) as client:
    existing = client.read_automations_by_name(AUTOMATION_NAME)
if existing:
    automation.id = existing[0].id
automation.update() if automation.id is not None else automation.create()
```

O evento só é aceito quando o flow de coleta conclui; então
`RunDeployment` inicia o processamento de indenizações com o horário da
execução. O código real também rejeita Automations duplicadas antes de
atualizar ou criar o registro.

**Saída:** a execução Prefect registra o estado de cada flow/task. O flow do
relatório devolve bytes PDF; deployments de coleta executam conforme a
agenda/evento configurados.

## 6. HTML e documentos PDF

### Python-Markdown

**APIs usadas:** `markdown.markdown`, `Extension` e `Treeprocessor`.

```python
html_da_analise = markdown.markdown(
    escape(analise, quote=False),
    extensions=["tables", "fenced_code", "sane_lists", _ExtensaoSeguranca()],
)
```

`markdown.markdown` converte a resposta do agente de Markdown em HTML;
`tables`, `fenced_code` e `sane_lists` habilitam tabelas, blocos de código e
listas. A extensão do projeto modifica links e imagens depois da conversão.
O `escape` ocorre antes da conversão para impedir HTML ativo fornecido pelo
agente.

**Saída ilustrativa:** `analise="**Chuva:** 3 mm"` gera HTML com
`<strong>Chuva:</strong>` dentro de um parágrafo. A extensão do projeto também
neutraliza HTML e links que não passam pela política de segurança.

### Playwright

**APIs usadas:** `sync_playwright`, `chromium.launch`, `browser.new_page`,
`page.set_content`, `page.wait_for_function`, `page.pdf` e `browser.close`.

```python
page.set_content(html, wait_until="load", timeout=60000)
page.wait_for_function(
    "window.relatorioPronto || window.relatorioErro",
    timeout=60000,
)
pdf = page.pdf(
    format="A4",
    print_background=True,
    prefer_css_page_size=True,
)
```

O backend só imprime depois que as figuras Plotly sinalizam conclusão. A
função também verifica carregamento dos tiles do mapa e fecha o Chromium em
`finally`. Os bytes retornam ao `dcc.Download`; não são uma imagem da página.
Veja [Geração do relatório PDF](../relatorio_pdf.md).

**Saída:** `page.pdf(...)` retorna `bytes` de um PDF A4; a primeira parte
contém a assinatura `b"%PDF-"`. Timeout ou falha nos gráficos/tiles interrompe
a impressão e não gera arquivo de sucesso.

### pypdf

**API usada:** `PdfReader` nos testes do relatório para extrair texto do PDF.

```python
reader = PdfReader(BytesIO(pdf))
texto = "\n".join(page.extract_text() for page in reader.pages)
assert "Alertas de risco simulados" in texto
```

O teste confirma que texto e seções essenciais foram impressos e não ficaram
somente em Markdown. Extração de texto não testa sozinha cores, gráficos,
quebras de página ou legibilidade visual.

**Saída:** `texto` contém texto extraído das páginas, por exemplo
`"Alertas de risco simulados"`. A extração não valida conteúdo que exista
somente como imagem ou gráfico.

## 7. Documentação do projeto

### MkDocs

**Comandos usados:** `mkdocs serve`, `mkdocs build --strict` e configuração
por `docs/mkdocs.yml`.

```powershell
mkdocs build --strict -f docs\mkdocs.yml
```

`build` gera o site; `--strict` converte avisos de documentação em falhas.
`serve` publica uma prévia com recarga de alterações. No container, o serviço
executa `mkdocs serve --dev-addr=0.0.0.0:8000`.

**Saída:** um build sem avisos termina com `Documentation built in ...`; com
`--strict`, qualquer aviso encerra o comando com código diferente de zero.

### MkDocs Material

**Configuração usada:** `theme.name`, `theme.language` e `theme.features`.

```yaml
theme:
  name: material
  language: pt-BR
  features:
    - navigation.sections
    - navigation.top
    - content.code.copy
```

O tema controla navegação e apresentação; os snippets e seus conteúdos vêm
dos arquivos Markdown e do código Python, não do tema.

**Resultado visual:** navegação em seções, botão para copiar blocos de código
e tema/material aplicados ao site; o tema não gera exemplos nem altera APIs.

### MkDocs GLightbox

**Configuração usada:** plugin `glightbox`, para ampliar imagens clicadas.

```yaml
plugins:
  - search
  - glightbox
```

As imagens documentais vinculadas pelo Markdown podem abrir em uma camada
ampliada. O plugin não altera figuras Plotly nem screenshots embutidos em
iframes.

**Resultado:** clicar em uma imagem elegível abre a visualização ampliada
sobre a página; fechar a camada retorna ao ponto de leitura.

### mkdocstrings

**Diretiva usada:** `:::` com handler `python`, caminhos de módulos, filtros
de membros e docstrings Google.

```markdown
::: dashboard.relatorio
    options:
      members:
        - montar_html
        - gerar_pdf
```

O plugin coleta assinaturas, documentação e fonte dos símbolos declarados.
Os módulos precisam estar disponíveis no build; o Dockerfile de docs copia
os pacotes Python referenciados, incluindo `scripts/`.

**Saída:** a página publicada mostra cabeçalhos, assinaturas, docstrings e
fonte para os símbolos listados na diretiva; símbolos ausentes do pacote não
são fabricados pelo plugin.

### PyMdown Extensions

**Extensões usadas:** `admonition`, `pymdownx.details` e
`pymdownx.superfences`, esta última com fence customizada para Mermaid.

```yaml
markdown_extensions:
  - admonition
  - pymdownx.details
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
```

Elas habilitam avisos, blocos expansíveis e diagramas Mermaid nos documentos.
São recursos da renderização Markdown; não alteram a lógica do painel.

**Resultado:** avisos, detalhes expansíveis e diagramas Mermaid são
renderizados como elementos HTML da documentação.

## 8. Testes e automação

### pytest

**APIs usadas:** `@pytest.fixture`, `pytest.raises`, `monkeypatch`,
`tmp_path` e parametrização em testes.

```python
import pytest
from itsdangerous import BadSignature, URLSafeSerializer

def test_assinatura_alterada_e_rejeitada():
    signer = URLSafeSerializer("chave-de-teste", salt="relatorio-painel")
    token = signer.dumps({"cultura": "Soja"})
    with pytest.raises(BadSignature):
        signer.loads(token + "alterado")
```

O exemplo executável mostra `pytest.raises` verificando a falha real do token
assinado.
`@pytest.fixture` compartilha preparação, `monkeypatch` isola
variáveis/dependências, `tmp_path` fornece diretório temporário e
`pytest.mark.parametrize` roda a mesma asserção com vários valores. Os testes
do projeto usam dados sintéticos para não consultar APIs durante teste
unitário.

**Saída ao executar este exemplo:** `1 passed`. Em testes parametrizados,
cada conjunto de parâmetros aparece como um caso; dois casos concluídos
aparecem como
`2 passed`; se uma asserção falhar, pytest informa o valor esperado e o
recebido.

### pytest-cov

**Comandos usados:** `pytest --cov`, `--cov-report=term-missing` e
`--cov-report=html`.

```powershell
uv run pytest --cov --cov-report=term-missing --cov-report=html
```

O terminal mostra linhas sem cobertura; HTML cria `htmlcov`. As pastas
incluídas e omitidas são configuradas em `[tool.coverage.run]` no
`pyproject.toml`.

**Formato do resultado:** o terminal apresenta `Name`, `Stmts`, `Miss`,
`Cover` e, com `term-missing`, `Missing`; o HTML detalha linhas cobertas e
não cobertas. Percentuais dependem da suíte executada, portanto não são
inventados neste exemplo.

### Ruff

**Comandos usados:** `ruff check` para lint e `ruff format --check` para
verificar formatação.

```powershell
uv run task lint
uv run task format-check
```

As regras são declaradas em `[tool.ruff]`, incluindo as verificações de
docstrings em convenção Google. `--check` reporta diferenças sem reformatar
arquivos.

**Saída em sucesso:** `All checks passed!`; caso haja violação, Ruff informa
arquivo, linha, regra e sugestão quando disponível.

### taskipy

**API usada:** tarefas nomeadas em `[tool.taskipy.tasks]`, executadas como
`uv run task <nome>`.

```toml
[tool.taskipy.tasks]
test = "pytest"
lint = "ruff check src scripts dashboard agente"
dashboard = "python -m dashboard.app"
```

O exemplo define atalhos reprodutíveis do projeto; `taskipy` não executa
tarefas em background nem substitui as ferramentas chamadas.

**Saída:** taskipy mostra e devolve o resultado do comando chamado (por
exemplo, resumo de pytest); o código de saída indica sucesso ou falha da
tarefa subjacente.

### uv

**Comandos usados:** `uv sync`, `uv run`, `uv add` e execução de tasks.

```powershell
uv sync
uv run task test
uv run task dashboard
```

`sync` instala o ambiente conforme lockfile e grupos selecionados; `run`
executa dentro do ambiente. A lista declarada e as versões resolvidas ficam
em `pyproject.toml` e `uv.lock`.

**Saída:** `uv sync` informa os pacotes sincronizados; `uv run task test`
mostra o resultado de pytest no mesmo ambiente controlado pelo lockfile.

## 9. Bibliotecas auxiliares e legado

### Pandas — módulo auxiliar legado

Pandas aparece em `docs/app.py`, dashboard auxiliar fora da navegação ativa
do Calango Agro. A chamada principal é `pd.read_sql(query, connection)`,
que materializa o resultado SQL como DataFrame:

```python
df = pd.read_sql(query, connection)
```

Esse não é o caminho usado pelo painel agro atual, que consulta SQLite com
`sqlite3`. O guia de Pandas está fora da navegação principal.

**Saída ilustrativa:** `df` é um DataFrame; `df.to_dict("records")` produz
uma lista de dicionários com uma entrada por linha retornada pela consulta.
O conteúdo depende do banco legado.

### SQLAlchemy — módulo auxiliar legado

SQLAlchemy também aparece apenas em `docs/app.py`, para criar engine e enviar
consultas parametrizadas no dashboard antigo:

```python
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
with engine.connect() as connection:
    rows = connection.execute(text("SELECT 1")).all()
```

`create_engine` prepara conexões; `text` marca SQL textual para execução.
O painel atual não usa ORM nem SQLAlchemy: usa `sqlite3` diretamente. O guia
está fora da navegação principal e não representa uma dependência ativa do
painel Calango Agro.

**Saída ilustrativa:** para `SELECT 1` em um engine disponível,
`rows` contém uma linha com o valor `1` (por exemplo, `[(1,)]`).

## 10. Onde consultar

- [Guias individuais de cada biblioteca](../bibliotecas.md): conceitos,
  limitações e exemplos adicionais.
- [Módulos Dash e PDF](../codigo.md#modulos-dash-pdf): assinaturas,
  docstrings e implementação das funções.
- [Painel Dash](../dashboard.md): componentes, callbacks, filtros e
  atualizações da interface.
- [Relatório PDF](../relatorio_pdf.md): transporte do contexto, análise do
  agente, estrutura HTML, tabelas, estilos e renderização.
- Manifesto principal `pyproject.toml`: dependências e tarefas do projeto.
