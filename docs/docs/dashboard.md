# Painel Calango Agro: construção e funcionamento com Dash

Este capítulo descreve a página agroclimática implementada em
`dashboard/app.py`: sua estrutura visual, os componentes Dash, os gráficos
Plotly, os callbacks, a atualização dos dados e as saídas que a pessoa usuária
vê. Os trechos são baseados no código atual; partes omitidas estão indicadas.

Atalhos para as referências geradas diretamente dos módulos:
[interface Dash](codigo.md#modulo-dashboard-app),
[fluxo PDF](codigo.md#modulo-dashboard-fluxo-relatorio) e
[gerador HTML/PDF](codigo.md#modulo-dashboard-relatorio).

> **Dash e Plotly têm papéis diferentes.** Dash monta a página e conecta os
> controles a funções Python. Todos os gráficos exibidos em `dcc.Graph` são
> figuras Plotly. O mapa alternativo de satélite, porém, é um documento HTML
> Folium dentro de um `html.Iframe`; não é um gráfico Plotly.

Para a referência das bibliotecas, consulte os guias de
[Dash](bibliotecas/dash.md), [Plotly](bibliotecas/plotly.md) e
[Folium](bibliotecas/folium.md).
Para a página dedicada ao módulo e seu código-fonte, acesse
[Módulo Dash `dashboard.app`](modulo_dash.md).

## 1. Visão geral da arquitetura

```mermaid
flowchart TD
    Browser["Navegador: componentes Dash"] <-->|"eventos e propriedades"| App["dashboard/app.py: layout e callbacks"]
    App -->|"consulta e montagem do contexto"| Services["dashboard/servicos.py"]
    Services -->|"HTTP /v1/weather"| API["FastAPI do worker"]
    API -->|"dados atuais, histórico e previsão"| Meteo["Open-Meteo"]
    Services -->|"consultas locais"| DB["SQLite: clima, produtividade, cadastro e seguro simulado"]
    App -->|"geometria municipal"| Geobr["geobr / GeoPandas"]
    App -->|"figuras"| Plotly["Plotly: mapa OSM e gráficos"]
    App -->|"modo clima"| Agent["LangChain + ChatGroq"]
    App -->|"modo seguro"| Local["regras locais de seguro simulado"]
    App -->|"cadastro e PDF"| Prefect["flows e tasks Prefect"]
    Prefect --> PDF["HTML e PDF renderizados pelo Playwright"]
```

O painel não busca diretamente dados meteorológicos no navegador. O callback
Python consulta a API interna, que por sua vez consulta o Open-Meteo e valida
a resposta. O SQLite fornece os catálogos, as médias climáticas históricas,
os rendimentos estaduais e os cadastros usados na interface.

O cadastro guarda um ponto representativo da malha municipal; esse ponto é
usado para consultar o clima. O callback de mapas busca separadamente o
centroide geométrico e o limite municipal para desenhar as visualizações.

Os valores de referência têm naturezas distintas:

- A API fornece condições atuais, 30 dias históricos e 7 dias previstos.
- O desvio climático compara o último dia histórico completo com uma média
  mensal histórica estadual. Para precipitação, divide-se a média mensal pelos
  dias do mês: é uma aproximação diária, não uma normal diária observada.
- O rendimento é calculado com os valores estaduais positivos disponíveis
  para a UF e a cultura entre 2023 e 2025. Não é uma medição nem uma previsão
  de produtividade do município.

## 2. Como a página é construída

O ponto de entrada é `criar_app(database, api_url)`, em `dashboard/app.py`.
Essa função prepara o esquema local, define a URL da API e cria uma aplicação
Dash. `main()` carrega o `.env`, importa cadastros iniciais e inicia o servidor
local, normalmente em `127.0.0.1:8050`.

```python
app = Dash(__name__, title="Calango Agro", suppress_callback_exceptions=True)
app.layout = html.Main([...])
```

`Dash(...)` inicializa a aplicação; `app.layout` recebe a árvore visual da
página. `suppress_callback_exceptions=True` é usado porque parte dos
componentes da área de dados é montada dinamicamente. Isso não dispensa as
validações dos callbacks.

### Componentes visuais usados

O layout usa os componentes HTML do Dash (`dash.html`, importados como `html`)
para estrutura e texto, e `dash.dcc` para controles interativos e gráficos.
O CSS em `dashboard/assets/estilo.css` define cores, painéis, cartões, grades
e comportamento responsivo.

| Região | Elementos Dash | O que aparece ou faz na página |
|---|---|---|
| Cabeçalho | `html.Main`, `html.Header`, `html.Img`, `html.Div`, `html.Span`, `html.H1`, `html.P` | Logo Calango Agro, título “Clima e produtividade”, subtítulo e selo de monitoramento. |
| Cadastro | `html.Details`, `html.Summary`, `dcc.Dropdown`, `html.Button`, `html.Div` | Formulário expansível para escolher UF, município e cultura IBGE, cadastrar e ver o resultado. |
| Filtros de análise | `html.Section`, `dcc.Dropdown`, `html.Button` | UF, município, cultura e botão “Atualizar clima”. |
| Carregamento e estado | `dcc.Loading`, `dcc.Store`, `html.Div` | Spinner durante a consulta, conteúdo `dados`, contexto, token de relatório, histórico e indicadores de operação. |
| Clima e alertas | `html.Section`, `html.Article`, `html.Table`, `html.Thead`, `html.Tbody`, `html.Tr`, `html.Th`, `html.Td`, `html.Small` | Cartões diários, valores atuais, tabela de previsão e avisos de risco/desvio. |
| Mapas e gráficos | `dcc.Graph`, `dcc.RadioItems`, `html.Iframe`, `html.Button` | Mapa Plotly/OpenStreetMap, mapa Folium/NASA, alternância e centralização, gráficos de clima, vento e rendimento. |
| Relatório | `html.Button`, `dcc.Download`, `dcc.Loading`, `html.P` | Solicitação, estado de geração, mensagens e download do PDF. |
| Conversa | `dcc.RadioItems`, `dcc.Textarea`, `html.Button`, `html.Div`, `dcc.Markdown`, `dcc.Loading` | Modo de conversa, histórico em balões, campo de pergunta, envio, limpeza e status. |

O helper `icone(nome, tamanho)` usa `dash-iconify` para inserir ícones
decorativos. O texto dos botões e títulos continua identificando a ação sem
depender somente do desenho do ícone.

Os gráficos criados com Plotly são:

1. **Mapa de ruas**: `go.Scattermap`, com centroide municipal e, quando
   disponível, contorno municipal.
2. **Temperatura e precipitação**: barras de chuva e linhas de temperatura
   média em eixos Y separados.
3. **Vento máximo diário**: linhas históricas e previstas em km/h.
4. **Rendimento estadual**: barras por ano e cultura da UF selecionada.

Cada figura é entregue ao componente `dcc.Graph`. A visualização satélite é
uma exceção: Folium cria o HTML com mosaico histórico Blue Marble da NASA,
limite e marcador, exibido por `html.Iframe`.

Exemplo de componentes efetivamente usados no layout:

```python
dcc.Dropdown(placeholder="UF cadastrada", id="filtro-uf"),
dcc.Dropdown(placeholder="Município cadastrado", id="filtro-cidade"),
dcc.Dropdown(placeholder="Cultura", id="filtro-cultura"),
html.Button("Atualizar clima", id="atualizar", n_clicks=0),
dcc.Graph(id="grafico-clima", figure=chuva),
```

Os dropdowns são filtros dependentes; o botão possui contador de cliques para
acionar o callback. `dcc.Graph` apresenta uma figura Plotly; antes de haver
dados, recebe uma figura vazia com orientação ao usuário.

### Estado mantido no navegador

`dcc.Store` compartilha valores entre callbacks sem mostrar um controle visual.
No painel:

| Store | Conteúdo e finalidade |
|---|---|
| `cadastro-versao` | Contador incrementado quando o cadastro é concluído; sinaliza que as opções devem ser relidas. |
| `contexto` | Dados climáticos e referências da seleção atualmente carregada; alimenta indicadores e chat. |
| `contexto-relatorio` | Token assinado do recorte destinado à geração do PDF. |
| `historico-chat` | Mensagens da conversa; `storage_type="memory"` mantém o estado somente enquanto a página está aberta. |
| `relatorio-em-andamento` | Marca que o fluxo do PDF está executando. |
| `chat-em-andamento` | Marca que a resposta do chat está sendo processada. |

Os `dcc.Store` sem `storage_type` também usam memória do navegador por padrão.
Esses stores não são banco de dados nem autenticação. O servidor valida
seleções e o token assinado antes de usar os dados para o relatório.

## 3. Callbacks: conceito, configuração e execução

Um callback é uma função Python ligada a propriedades de componentes. O
decorador `@app.callback` declara:

- **`Output(componente, propriedade)`**: o valor que a função atualiza;
- **`Input(componente, propriedade)`**: uma alteração que dispara a função;
- **`State(componente, propriedade)`**: um valor lido quando há disparo, mas
  que não dispara a função sozinho.

O argumento do callback vem na ordem em que `Input`s e depois `State`s foram
declarados. Se houver várias saídas, a função retorna uma tupla na mesma ordem.
`prevent_initial_call=True` impede chamadas iniciais em callbacks em que o
código exige uma ação explícita. `running` atualiza uma propriedade enquanto
uma operação está em curso.

Declaração real do callback principal:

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

O código acima mostra a declaração de dependências; o corpo foi omitido para
destacar a configuração. A tupla de retorno deve manter essa mesma ordem.

Trechos reais dos retornos do callback `atualizar`:

```python
if not codigo or not cultura:
    return (
        html.Div(
            [
                html.Div(
                    "Cadastre um município e selecione uma cultura para iniciar.",
                    className="panel",
                ),
                visualizacoes(None, None, None),
            ]
        ),
        None,
        None,
    )

# Após consulta e montagem dos componentes:
return conteudo, contexto, assinador.dumps(snapshot)
```

Os três retornos correspondem, na ordem, a `dados`, `contexto` e
`contexto-relatorio`. Para uma seleção incompleta, o primeiro retorno exibe
instrução e gráficos vazios e os dois Stores são limpos. Após sucesso, os
componentes, o dicionário de contexto e o token assinado substituem esses
valores. Em falha de dados, o painel mostra erro e também limpa os Stores,
evitando que contexto anterior pareça ser atual.

`no_update` mantém a propriedade de saída como estava; `None` limpa o store ou
conteúdo quando a lógica assim determina. A diferença é importante: um erro
ou uma seleção inválida não deve transformar dados antigos em dados da nova
seleção.

### Mapa completo dos callbacks

| Callback | O que o dispara (Inputs) | O que lê (State) | O que atualiza e resultado |
|---|---|---|---|
| `opcoes_catalogo` | UF do cadastro. | — | `cadastro-cidade.options`: lista de municípios daquela UF; sem UF, lista vazia. |
| `opcoes_cultura_cadastro` | UF do cadastro. | — | `cadastro-cultura.options`: culturas IBGE com rendimento válido para a UF. |
| `registrar` | Clique em “Cadastrar / atualizar”. | UF, código do município, cultura e versão. | Mensagem em `cadastro-status`; se houver sucesso, incrementa `cadastro-versao`. |
| `opcoes_uf` | `cadastro-versao`. | UF atualmente selecionada. | UFs encontradas nos cadastros e uma seleção ainda válida; caso contrário usa a UF padrão disponível ou a primeira. |
| `opcoes_cidades` | UF selecionada ou versão do cadastro. | Município selecionado. | Municípios cadastrados daquela UF; mantém seleção válida, senão tenta município padrão ou primeiro disponível. |
| `opcoes_culturas` | UF selecionada. | Cultura selecionada. | Culturas disponíveis naquela UF; mantém a escolha se ainda válida ou seleciona a primeira. |
| `disponibilidade` | UF, município, cultura, versão, contexto, token e estados de execução. | — | Habilita/desabilita botões, pergunta, limpeza e modos; informa se falta cadastro ou aguardar dados. |
| `atualizar` | Município, cultura, botão “Atualizar clima” ou versão do cadastro. | — | Atualiza a área `dados`, o `contexto` e o token `contexto-relatorio`. |
| `selecionar_mapa` | Tipo de mapa, município ou botão de centralizar. | — | Estilo/figura Plotly, iframe alternativo, status e texto da fonte do mapa. |
| `baixar_relatorio` | Clique em “Gerar relatório PDF”. | Token, município, cultura e UF atuais. | Arquivo em `download-relatorio` e status; `running` marca geração em andamento. |
| `perguntar` | Envio, limpeza, município, cultura ou modo. | Pergunta, contexto, histórico e UF. | Histórico, balões da conversa, mensagem de status e campo de pergunta; `running` marca a chamada. |

## 4. Cadastro e filtros encadeados

### Cadastro de município e cultura

O bloco “Cadastrar ou atualizar município” é um `<details>`/`<summary>` HTML
nativo estilizado pelo CSS. A pessoa seleciona UF, município e cultura, e
aciona o botão. O callback valida que o código IBGE pertence à UF e chama
`executar_cadastro`, que dispara o flow Prefect `cadastrar-cidade-e-seguro`.

O flow reaproveita coordenadas de um cadastro existente; para município novo,
consulta a malha geográfica com `geobr` e obtém ponto representativo. Depois,
registra município e apólice simulada na base SQLite. Limites e valor são
gerados aleatoriamente para demonstração; não representam contrato real.

**Saída exibida:** “Município cadastrado ou atualizado com sucesso.” A versão
do cadastro aumenta e os callbacks de filtros e dados são notificados. Em
falha, o painel registra o erro e mostra “Não foi possível cadastrar o
município: ...”.

O código do callback valida os três campos e só incrementa a versão após o
flow completar:

```python
if not uf or not codigo or not cultura:
    return "Selecione UF, município e cultura.", no_update
if codigo not in {item[0] for item in catalogo(uf, database)}:
    return "O município selecionado não pertence a esta UF.", no_update
executar_cadastro(codigo, uf, cultura, database)
return "Município cadastrado ou atualizado com sucesso.", versao + 1
```

O primeiro retorno preenche `cadastro-status` sem alterar a versão; o retorno
de sucesso atualiza o texto e sinaliza aos callbacks de opções e dados que o
cadastro mudou.

### Filtros UF → município → cultura

Os três filtros são encadeados:

1. `opcoes_uf` lista apenas UFs com municípios cadastrados.
2. `opcoes_cidades` consulta municípios cadastrados da UF escolhida.
3. `opcoes_culturas` consulta culturas com dados positivos disponíveis para a
   UF, mantendo a cultura selecionada se ela continuar válida.

Quando o cadastro muda, `cadastro-versao` força a releitura das opções. Se a
seleção existente deixou de ser válida, o callback usa a opção padrão
disponível ou a primeira opção encontrada. Se não houver opções, o valor fica
sem seleção.

O filtro UF serve para restringir os dropdowns de município e cultura. O
callback `atualizar` recebe o código do município e a cultura; localiza a UF
do município cadastrado antes de buscar dados. A troca de município/cultura
inicia a atualização automaticamente; o botão “Atualizar clima” pode iniciar
ou repetir a mesma atualização. Não há `dcc.Interval`: os dados não são
atualizados em uma frequência automática.

Exemplo fictício de opções retornadas a um dropdown:

```python
[{"label": "Cidade Exemplo", "value": 3106200}]
```

Na página, o rótulo legível aparece na lista; o valor associado é o código
IBGE usado pelo callback. A UF fica selecionada como sigla e as culturas são
apresentadas como nomes.

## 5. Atualização dos dados e saídas na página

### Etapas do callback `atualizar`

1. Se não houver município ou cultura, apresenta “Cadastre um município e
   selecione uma cultura para iniciar.” e gráficos vazios.
2. Revalida município cadastrado e cultura correspondente; seleção inválida
   gera aviso, em vez de consultar a API.
3. Busca os rendimentos anuais no SQLite e consulta
   `GET /v1/weather?latitude=...&longitude=...` com timeout. A API entrega
   condições atuais, 30 dias históricos e 7 dias previstos.
4. `montar_contexto` escolhe o último dia completo do histórico, calcula a
   referência da UF/mês e agrega os rendimentos estaduais positivos.
5. Monta componentes HTML para a previsão, cartões, desvios, riscos, mapas,
   gráficos e tabelas; guarda contexto e snapshot assinado para as próximas
   ações.

Após o sucesso, a área `dados` é montada nesta ordem:

1. cartões de previsão diária;
2. título do município/UF/cultura e quatro cartões-resumo;
3. painel de desvios em relação às referências;
4. painel de alertas de risco simulados;
5. mapa e três gráficos Plotly;
6. tabela da previsão diária;
7. tabela de rendimento estadual por ano.

Esse conteúdo é substituído a cada nova seleção; não é acrescentado como
histórico de consultas.

Trecho da consulta climática em `dashboard/servicos.py`:

```python
response = requests.get(
    f"{api_url.rstrip('/')}/v1/weather",
    params={"latitude": cidade.latitude, "longitude": cidade.longitude},
    timeout=(5, 35),
)
response.raise_for_status()
payload = response.json()
```

O endereço final evita barra duplicada; coordenadas são transmitidas como
parâmetros. O timeout limita conexão e leitura; `raise_for_status()` transforma
HTTP de erro em exceção e a função verifica se o JSON é objeto.

### O que é atualizado

| Elemento | Conteúdo apresentado após atualização |
|---|---|
| `previsao_semana` | Cartões para hoje e os próximos seis dias. O cartão de hoje acrescenta temperatura, umidade e vento atuais; os demais mostram mín./máx. e chuva prevista. |
| Cartões de resumo | Temperatura atual, vento atual, chuva acumulada prevista para 7 dias e média histórica de rendimento estadual. |
| Indicadores de desvio | Último dia histórico completo contra médias mensais históricas da UF; temperatura em °C e chuva aproximada em mm/dia. |
| Alertas simulados | Classificação de temperatura/chuva atual, nível agregado, fator financeiro demonstrativo e uma linha por dia previsto. |
| `grafico-mapa` | Centroide municipal e, no mapa Plotly, contorno municipal quando disponível. |
| `grafico-clima` | Últimos 14 dias históricos e série prevista: precipitação em barras, temperatura média em linhas. |
| `grafico-vento` | Vento máximo diário histórico e previsto. |
| `grafico-produtividade` | Rendimento estadual anual para a cultura selecionada. |
| Tabelas | Previsão diária de chuva, temperatura média e vento; rendimento estadual por ano. |

Cada cartão de previsão é um `html.Article`; para hoje, o código acrescenta
temperatura, umidade e vento atuais antes dos dados diários:

```python
html.Article(
    [
        html.Strong(f"{'Hoje · ' if hoje else ''}{dias[data.weekday()]}"),
        html.Span(data.strftime("%d/%m/%Y")),
        html.Span(simbolo, className="weather-icon", role="img"),
        html.Span(descricao, className="weather-description"),
        *informacoes,
    ],
    className="weather-card weather-today" if hoje else "weather-card",
)
```

Saída ilustrativa de um cartão:

```text
Hoje · terça-feira             12/08/2025
☀️ Céu limpo
Agora: 26.4 °C                 Umidade atual: 62.0 %
Vento atual: 12.0 km/h         Mín. 18.0 °C
Máx. 29.0 °C                   Chuva prevista: 2.4 mm
```

Os dados do cartão de hoje não são uma observação de estação local: as
condições atuais são modeladas pela fonte meteorológica. Os seis cartões
seguintes exibem a condição e os valores previstos para cada data.

Exemplo de saída dos cartões para valores **fictícios**:

```text
Temperatura atual                 26.4 °C
Vento atual                       12.0 km/h
Chuva prevista 7 dias             18.5 mm
Rendimento estadual histórico     3200.0 kg/ha
```

O texto junto ao rendimento informa quantos anos entre 2023–2025 tinham
rendimento positivo e avisa que a média estadual não é uma previsão municipal.
Se um valor estiver ausente, `texto_numero` mostra “Indisponível”.

Exemplo de saída de comparação, também ilustrativa:

```text
Temperatura diária: 3.00 °C acima da referência (25.00 °C).
Precipitação diária: 1.00 mm/dia abaixo da referência (4.00 mm/dia).
```

Quando não há observação ou referência, a saída é “Dados insuficientes para
comparação.” A tolerância de `0.005` evita classificar diferenças muito
pequenas como acima/abaixo.

As duas tabelas da página são compostas com `html.Table`, cabeçalho
`html.Thead` e linhas `html.Tr`/células `html.Td`. A tabela de previsão mostra
data, temperatura média, precipitação e vento; a tabela de rendimento mostra
ano e rendimento estadual. Exemplo fictício:

```text
Previsão:      12/08/2025 | 23.5 °C | 2.4 mm | 18.0 km/h
Rendimento:    2023       | 3200.0 kg/ha
```

### Gráficos Plotly

`grafico_clima` cria uma `go.Figure` com dois tipos de traces. A chuva usa
barras e a temperatura média, linhas e marcadores no segundo eixo:

```python
for label, days, color in (
    ("Histórico", clima["daily_history"][-14:], "#247a54"),
    ("Previsão", clima["daily_forecast"], "#d48b28"),
):
    figure.add_bar(
        name=f"Chuva {label}",
        x=[day["date"] for day in days],
        y=[day["precipitation_mm"] for day in days],
        marker_color=color,
    )
    figure.add_scatter(
        name=f"Temperatura média {label}",
        x=[day["date"] for day in days],
        y=[day.get("temperature_mean_c") for day in days],
        mode="lines+markers",
        yaxis="y2",
    )
```

Este é o núcleo de `grafico_clima` em `dashboard/app.py`. O callback inclui
os 14 dias históricos mais recentes e os 7 dias previstos; o layout identifica
unidades e legenda. Na tela, a pessoa vê eixo de chuva à esquerda, eixo de
temperatura à direita e distinção visual entre histórico e previsão.

`grafico_vento` constrói traces de linha por período, com unidade km/h.
`grafico_produtividade` constrói barras com `ano` no eixo X e `rendimento` no
eixo Y, identificando a unidade obtida da própria lista. Um `dcc.Graph` recebe
cada figura; quando não há dados, `_grafico_vazio` mostra um título e a
mensagem no centro, em vez de inventar zeros.

### Mapa

O controle `mapa-tipo` alterna:

- **Mapa (OpenStreetMap)**: figura Plotly `go.Scattermap`; marcador no
  centroide e geometria municipal como trace de linhas. O botão “Centralizar
  no município” altera `uirevision` para reiniciar a visualização.
- **Satélite NASA**: Folium gera HTML com o mosaico Blue Marble histórico
  (2004, resolução declarada de 500 m), limite e marcador. Dash o apresenta
  em `html.Iframe`; erros de tiles são mostrados sobre o mapa.

O texto abaixo do mapa identifica fonte e limitações. O mosaico satélite não
representa a lavoura atual; o PDF usa mapa OpenStreetMap. A solicitação dos
tiles envia a localização ao provedor do mapa selecionado.

Trecho real do ramo OpenStreetMap do callback:

```python
mapa = grafico_mapa(
    latitude, longitude, cidade.nome, "Centroide municipal", 12, limite
)
mapa.update_layout(uirevision=f"{codigo}:{cliques or 0}")
return {}, mapa, None, "", fonte
```

O mapa é fornecido como figura Plotly; o retorno vazio de `style` deixa o
gráfico visível, `None` limpa o iframe alternativo e as duas strings atualizam
status e fonte. Ao selecionar NASA, o callback oculta o gráfico e coloca o
HTML Folium no iframe. No PDF, o mapa Plotly usa as coordenadas registradas
no cadastro, que são o ponto representativo municipal.

**Saída visual:** marcador verde e contorno municipal sobre o mapa de ruas;
no modo NASA, mosaico histórico, marcador e um aviso caso os tiles falhem.

## 6. Alertas de risco simulados

`painel_risco` recebe o clima e a apólice associada à cultura. Sem uma
combinação cadastrada, mostra:

```text
Cadastre esta cultura no município para gerar limites simulados.
```

Com apólice, `src/risco.py` classifica a temperatura atual e chuva prevista
acumulada em 7 dias. A tabela diária classifica a máxima de temperatura e
precipitação prevista de cada dia.

| Regra implementada | Resultado |
|---|---|
| Temperatura até 27 °C | Normal. |
| Temperatura acima de 27 °C e até o limite simulado | Alerta. |
| Temperatura acima do limite simulado | Crítico. |
| Chuva abaixo do limite mínimo simulado | Crítico. |
| Chuva igual/acima do limite mínimo e até 15 mm | Alerta. |
| Chuva acima de 15 mm | Normal. |

Os limites são aleatórios na apólice fictícia. O programa combina as duas
classificações usando a mais grave e aplica fator demonstrativo: Normal 0%,
Alerta 10%, Crítico 20%. Exemplo aritmético fictício:

```text
Temperatura atual: 35 °C; limite máximo: 40 °C → Alerta
Chuva em 7 dias: 5 mm; limite mínimo: 8 mm → Crítico
Nível combinado: Crítico; cálculo simulado: R$ 3000 × 20% = R$ 600
```

A página imprime “indenização simulada”, além de uma observação explícita de
que valores e limites são aleatórios e não representam contrato ou pagamento.
Essas regras não são diagnóstico agronômico, recomendação de plantio nem
decisão real de seguro.

O núcleo usado por `painel_risco` é:

```python
temperatura, chuva, nivel, fator = avaliar_risco(
    clima["temperature_current_c"],
    clima["rainfall_next_7d_mm"],
    maximo,
    minimo,
)
```

Os dois primeiros resultados alimentam os status de temperatura e chuva; o
nível pior e o fator resultante alimentam o aviso agregado e o valor
demonstrativo calculado como `valor_segurado * fator`. A tela formata o valor
com duas casas decimais, por exemplo `R$ 600.00`.

## 7. Relatório PDF

`contexto-relatorio` recebe um token assinado com o snapshot da seleção. Ao
clicar em “Gerar relatório PDF”, `baixar_relatorio`:

1. exige token e valida sua assinatura;
2. compara UF, município e cultura do snapshot com os filtros atuais;
3. confirma que a combinação de cidade, cultura e apólice existe;
4. verifica configuração Groq e `PREFECT_API_URL`;
5. monta figuras Plotly e chama `executar_fluxo`.

O flow Prefect encadeia recuperação dos dados em memória, redação de análise
pelo agente e geração do documento. `dashboard/relatorio.py` monta HTML com
tabelas e gráficos Plotly; Playwright/Chromium imprime o PDF. O callback
devolve `dcc.send_bytes(...)` e a página mostra “Relatório gerado. Revise a
análise antes de utilizá-la.” Se qualquer validação ou etapa falhar, o painel
mostra status de erro e não oferece um PDF fictício.

O retorno final do callback é:

```python
return dcc.send_bytes(pdf, "relatorio-calango-agro.pdf"), (
    "Relatório gerado. Revise a análise antes de utilizá-la."
)
```

O navegador recebe o arquivo pelo componente `dcc.Download`; a mensagem de
status confirma o sucesso e recomenda revisão profissional.

Enquanto o relatório está em andamento, `running` muda
`relatorio-em-andamento`; `disponibilidade` mantém o botão desabilitado. O
conteúdo do PDF não é colocado nos Stores do navegador.

Para a origem do contexto, o trabalho do agente, a estrutura do HTML, as
tabelas e a impressão com Playwright, consulte
[Geração detalhada do relatório PDF](relatorio_pdf.md).

## 8. Chat Calango AI

O painel tem dois modos, controlados por `dcc.RadioItems`:

- **Clima e produtividade (Groq)**: envia pergunta, histórico limitado e
  contexto selecionado para `agente.chat.responder`, com LangChain e
  `ChatGroq`. A ferramenta do agente devolve o contexto disponível; não busca
  outras cidades nem pesquisa livremente na internet.
- **Seguro simulado (local)**: consulta clima para a cidade e calcula a
  resposta com a lógica local de `agente.seguro`. A resposta não é gerada
  pela Groq, embora a obtenção do clima ainda dependa da API. Se LangSmith
  estiver habilitado, o trace de seguro pode registrar pergunta, histórico e
  resposta com valores fictícios.

O modo e controles só são habilitados quando há cadastro/apólice para a
combinação. O modo clima também exige contexto carregado; caso contrário, o
envio mostra “Carregue os dados de um município e cultura antes de perguntar.”
A área de conversa começa com uma saudação, mostra mensagens em balões,
identifica “Você”/“Calango AI” e hora local. `dcc.Markdown` formata respostas.

O callback escolhe a implementação de cada modo:

```python
if modo == "seguro":
    clima = consultar_clima(cidade, weather_url)
    resposta = responder_seguro(
        f"{cidade.nome}/{cidade.uf}",
        cultura,
        clima,
        apolice,
        pergunta=pergunta.strip(),
        historico=anteriores,
    )
else:
    resposta = responder(pergunta, contexto, anteriores)
```

Depois de gerar a resposta, ele grava um par de mensagens no Store e retorna
componentes para a conversa:

```python
return (
    {"codigo": codigo, "cultura": cultura, "modo": modo, "mensagens": mensagens},
    renderizar_conversa(mensagens),
    "",
    "",
)
```

Os quatro valores atualizam, na ordem, o histórico armazenado, os balões
visíveis, o status e o texto do campo. Na tela, a pergunta aparece no balão
“Você” e a resposta em “Calango AI”; após sucesso o campo fica vazio.

O campo limita a pergunta a 4.000 caracteres. O histórico é guardado em
memória na aba e a aplicação mantém até 20 mensagens (10 trocas); cada nova
pergunta envia no máximo as 18 mensagens anteriores. Ao alterar cidade,
cultura ou modo, a conversa é reiniciada. “Limpar conversa” também limpa o
histórico e a mensagem. Enquanto aguarda, `chat-em-andamento` aciona os
estados de carregamento/indisponibilidade.

Exemplos de saídas da área:

```text
Selecione uma cidade e cultura cadastradas.
Digite uma pergunta.
Configure GROQ_API_KEY ou GROQ_API no ambiente para usar o agente.
Não foi possível consultar a Groq. Verifique a configuração e os logs.
```

São mensagens condicionais, não respostas de sucesso. A interface alerta que
perguntas e contexto são enviados à Groq no modo clima. Com LangSmith
ativado, traces podem conter pergunta, histórico, contexto e resposta. Não
inclua dados pessoais, apólices reais ou credenciais.

## 9. Estados, erros e responsividade

- Antes de selecionar dados, o painel apresenta instrução de cadastro e
  gráficos vazios com mensagens como “Selecione um município e uma cultura.”
- Durante a consulta, `dcc.Loading` mostra o indicador de processamento sobre
  `dados`; carregamentos de relatório e chat também têm seus estados.
- Se a API falhar, aparece o alerta “API climática indisponível. Inicie o
  serviço e verifique a conexão.”; dados incompletos/JSON inválido geram
  mensagem própria e contexto/token são limpos.
- Falhas de geometrias deixam o mapa indisponível com uma mensagem de status;
  os outros gráficos podem continuar mostrando os dados que estão disponíveis.
- `role="status"`, `role="alert"`, `role="log"` e `aria-live="polite"`
  fornecem indicações acessíveis para mensagens dinâmicas.
- `estilo.css` organiza os filtros e cartões com `auto-fit`; em telas com
  largura até 800 px, os gráficos passam a uma coluna e alguns selos visuais
  são ocultados para liberar espaço.

Exemplo das regras responsivas existentes:

```css
.charts { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
@media (max-width: 800px) {
  .charts { grid-template-columns: 1fr; }
  .header-badge { display: none; }
}
```

Em uma tela larga, a grade mostra dois gráficos lado a lado; até 800 px,
empilha-os em uma coluna e oculta o selo do cabeçalho para economizar espaço.

## 10. Fluxo completo de uso

1. A página inicia e carrega o catálogo de cadastros.
2. Se necessário, a pessoa abre o formulário e cadastra município/cultura.
3. Escolhe UF, município e cultura nos filtros; município e cultura são
   restringidos conforme a seleção anterior.
4. A mudança dos filtros ou clique em “Atualizar clima” aciona o callback de
   atualização.
5. A API responde com séries meteorológicas; SQLite fornece referências e
   rendimento estadual.
6. A página renderiza cartões, desvios, alertas, mapas, gráficos e tabelas.
7. Opcionalmente, a pessoa conversa com o agente ou gera o relatório PDF.
8. A troca de seleção invalida o contexto anterior e inicia nova atualização.

Para assinaturas e docstrings de todos os módulos, consulte
[Código e docstrings](codigo.md); para o mapa de dependências entre pastas,
consulte [Componentes e fluxo de dados](componentes.md).
