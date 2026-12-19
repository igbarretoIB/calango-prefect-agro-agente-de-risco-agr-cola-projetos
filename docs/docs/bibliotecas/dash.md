# Dash

## Visão geral

Dash é um framework Python para criar aplicações web analíticas e interativas.
O desenvolvedor define uma árvore de componentes, inicia um servidor web e
registra funções Python chamadas *callbacks*. O navegador envia alterações de
propriedades ao servidor; o Dash executa o callback associado e devolve novas
propriedades para atualizar a página.

Neste projeto, Dash fornece a interface Calango Agro. O mesmo processo hospeda
layout, filtros, cadastro, mapa, indicadores, chat e acionamento do relatório.
Os gráficos são construídos com Plotly e os mapas HTML podem combinar Folium,
Branca e Plotly.

O projeto declara `dash>=3,<4` em `pyproject.toml`. Consulte o lockfile para
a versão exata do ambiente. APIs podem mudar entre releases; os exemplos desta
página foram escritos para o padrão Dash usado pelo repositório.

## Instalação e execução mínima

Com o ambiente Python do projeto criado pelo uv:

```powershell
uv sync --locked
uv run python -c "import dash; print(dash.__version__)"
```

Saída estrutural:

```text
versão do Dash instalada
```

Uma aplicação mínima:

```python
from dash import Dash, Input, Output, dcc, html

app = Dash(__name__)

app.layout = html.Div([
    dcc.Input(id="nome", value="Calango"),
    html.P(id="mensagem"),
])

@app.callback(
    Output("mensagem", "children"),
    Input("nome", "value"),
)
def apresentar(nome):
    return f"Olá, {nome}!"

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8050, debug=False)
```

O navegador começa com `Olá, Calango!`. Ao editar o campo, `value` muda,
`Input` dispara o callback e o texto em `mensagem.children` é substituído.
Use `Ctrl+C` para encerrar o processo de desenvolvimento.

## Criando uma aplicação: `Dash`

`Dash` é a classe principal. Ela recebe o nome do módulo, metadados da página,
dependências externas e opções de depuração:

```python
app = Dash(
    __name__,
    title="Calango Agro",
    suppress_callback_exceptions=True,
)
```

O uso real no projeto está em `dashboard/app.py`, dentro de `criar_app`.
Principais argumentos e efeitos:

| Argumento | Função |
|---|---|
| `name` | Identifica o módulo da aplicação. |
| `title` | Define o título exibido pela página. |
| `suppress_callback_exceptions` | Permite callbacks que referenciem componentes criados posteriormente. |
| `assets_folder` | Diretório estático padrão: `assets`. |
| `external_stylesheets` | Lista URLs ou arquivos de folhas de estilo. |
| `external_scripts` | Lista scripts externos opcionais. |
| `update_title` | Texto mostrado em atualização da página. |
| `serve_locally` | Escolhe recursos locais ou CDN em condições de execução suportadas. |
| `use_pages` | Habilita o sistema de páginas organizado por módulos. |

`app.layout` define a interface inicial. `app.callback` registra callbacks.
`app.server` expõe o servidor subjacente, útil para execução por um servidor
WSGI/ASGI compatível.

Para executar localmente no Calango:

```powershell
uv run task dashboard
```

A tarefa executa `python -m dashboard.app`. O processo usa `Dash.run` por
configuração do projeto e não deve ser exposto publicamente sem autenticação,
proxy, limites de origem e configuração de ambiente.

## Layout: componentes HTML e componentes Dash

### `html`

O módulo `dash.html` representa elementos HTML. Cada nome de elemento é uma
classe Python: `html.Div`, `html.Section`, `html.H1`, `html.P`, `html.Table`,
`html.Button`, `html.Label`, `html.Iframe`, `html.Span` e outros.

```python
from dash import html

pagina = html.Main([
    html.H1("Painel agroclimático"),
    html.Section([
        html.Label("Cidade", htmlFor="cidade"),
        html.P("Selecione uma cidade cadastrada."),
    ], className="panel"),
])
```

O primeiro argumento posiciona `children`. `className` corresponde ao atributo
HTML `class`; `htmlFor` corresponde a `for`; `id` conecta o elemento a callbacks.

### `dcc`: componentes interativos

`dcc` significa *Dash Core Components*. Os componentes mantêm propriedades
observáveis pelo navegador e pelo servidor.

| Componente | Propiedades principais | Uso |
|---|---|---|
| `dcc.Input` | `value`, `type`, `placeholder`, `debounce`, `disabled` | Texto e número. |
| `dcc.Textarea` | `value`, `placeholder`, `maxLength`, `disabled` | Texto longo. |
| `dcc.Dropdown` | `options`, `value`, `multi`, `clearable`, `searchable`, `disabled` | Seleção única ou múltipla. |
| `dcc.RadioItems` | `options`, `value`, `inline`, `disabled` | Alternativa exclusiva. |
| `dcc.Checklist` | `options`, `value`, `inline`, `disabled` | Alternativas independentes. |
| `dcc.Slider` | `min`, `max`, `step`, `value`, `marks`, `included` | Número em intervalo. |
| `dcc.RangeSlider` | `min`, `max`, `step`, `value`, `marks`, `allowCross` | Intervalo de dois valores. |
| `dcc.DatePickerSingle` | `date`, `display_format`, `disabled` | Uma data. |
| `dcc.DatePickerRange` | `start_date`, `end_date`, `display_format` | Período. |
| `dcc.Store` | `data`, `storage_type`, `clear_data` | Estado temporário no navegador. |
| `dcc.Loading` | `children`, `type`, `color`, `display`, `fullscreen` | Indicador de processamento. |
| `dcc.Graph` | `figure`, `config`, `style`, `selectedData`, `hoverData`, `clickData` | Figura Plotly. |
| `dcc.Download` | `data`, `filename` | Download gerado pelo servidor. |
| `dcc.Location` | `pathname`, `search`, `hash`, `href` | Estado da URL. |
| `dcc.Interval` | `interval`, `n_intervals`, `disabled`, `max_intervals` | Atualização periódica. |

Exemplo de formulário:

```python
from dash import dcc, html

formulario = html.Form([
    dcc.Dropdown(
        id="filtro-cidade",
        options=[
            {"label": "Campinas", "value": "3509502"},
            {"label": "São Paulo", "value": "3550308"},
        ],
        value="3509502",
        clearable=False,
        searchable=True,
        placeholder="Selecione o município",
    ),
    dcc.RadioItems(
        id="chat-modo",
        options=[
            {"label": "Clima", "value": "clima"},
            {"label": "Seguro", "value": "seguro"},
        ],
        value="clima",
        inline=True,
    ),
    dcc.Store(id="contexto", storage_type="memory"),
])
```

`options` usa `label` para texto exibido e `value` como dado enviado ao callback.
`clearable=False` impede seleção vazia no caso acima. `dcc.Store` mantém JSON
serializável; não substitui banco de dados e não é armazenamento seguro.

## Componentes usados no painel Calango

### `dcc.Graph`

```python
import plotly.graph_objects as go
from dash import dcc

figura = go.Figure(
    go.Scatter(
        x=["Hoje", "Amanhã"],
        y=[24.0, 26.0],
        mode="lines+markers",
        name="Temperatura",
    )
)
grafico = dcc.Graph(
    id="grafico-temperatura",
    figure=figura,
    config={"displayModeBar": True, "responsive": True},
)
```

`figure` recebe um objeto Plotly serializável. `config` controla recursos do
gráfico no navegador, como barra de ferramentas e responsividade.
`dcc.Graph` pode entregar propriedades como `hoverData`, `clickData` e
`selectedData` a callbacks.

O gráfico real é criado por funções como `grafico_temperatura`, que constrói
uma `go.Scatter`, usa o histórico diário e configura unidades e layout.

### `dcc.Store`

O projeto usa três formas principais de estado:

| Store | Finalidade |
|---|---|
| `contexto` | Dados atuais enviados ao chat. |
| `contexto-relatorio` | Recorte serializável usado pela geração do relatório. |
| `historico-chat` | Mensagens da conversa local da aba. |

```python
dcc.Store(id="contexto", data=None, storage_type="memory")
```

`storage_type="memory"` perde o valor ao recarregar a página; `"session"`
mantém o estado na aba do navegador; `"local"` persiste no navegador. No
Calango, `memory` limita dados climáticos e contexto à sessão da página ativa.

### `dcc.Loading`

```python
from dash import dcc

dcc.Loading(
    id="loading-clima",
    type="circle",
    children=html.Div(id="dados"),
)
```

O componente mostra indicador enquanto callbacks dependentes estão aguardando.
Ele não é um mecanismo de timeout, fila ou cancelamento. Operações longas
devem validar concorrência e liberar estado em todos os caminhos de erro.

### `dcc.Download`

O componente recebe `content`, `filename`, `type` e `base64` pela propriedade
`data`. A função `dash.dcc.send_bytes` é útil para PDF produzido na memória:

```python
from dash import dcc

@app.callback(
    Output("download-pdf", "data"),
    Input("baixar-pdf", "n_clicks"),
    prevent_initial_call=True,
)
def baixar(n_clicks):
    dados_pdf = bytes([0x25, 0x50, 0x44, 0x46])  # demonstração curta
    return dcc.send_bytes(dados_pdf, "calango-agro.pdf")
```

No projeto real, `executar_fluxo` devolve um PDF em memória e o callback usa
`dcc.send_bytes`. O layout contém `dcc.Download(id="download-pdf")`.
Em caso de falha, o callback não deve enviar bytes fictícios como sucesso.

## Callbacks

Um callback é uma função Python registrada com uma ou mais entradas e saídas.
Cada `Input` observa uma propriedade. Quando seu valor muda, o Dash chama a
função. Cada `Output` associa uma propriedade que a função pode atualizar.
`State` fornece o valor atual sem disparar o callback por si só.

### Assinatura básica

```python
from dash import Input, Output

@app.callback(
    Output("saudacao", "children"),
    Input("campo-nome", "value"),
)
def saudacao(nome):
    if not nome:
        return "Digite um nome."
    return f"Olá, {nome}."
```

O decorador define ordem e IDs. A função recebe um argumento por `Input` ou
`State`, na mesma ordem em que foram declarados. Ela deve retornar um valor
para cada `Output`, ou `no_update` para preservar uma saída específica.

### `Input`

`Input(component_id, component_property)` cria um disparador:

```python
Input("filtro-cidade", "value")
```

Ao trocar o município no dropdown, o callback é chamado. Inputs podem ser:
clique de botão, valor de dropdown, data, texto, propriedade de gráfico,
`n_intervals` ou valor de Store.

### `Output`

`Output(component_id, component_property)` declara uma propriedade que o
callback pode atualizar:

```python
Output("dados", "children")
```

A função pode usar elementos `html`, strings, listas de componentes, `None`,
figuras Plotly ou outros formatos aceitos pela propriedade.

### `State`

`State` fornece dados atuais sem iniciar o callback:

```python
@app.callback(
    Output("resultado", "children"),
    Input("buscar", "n_clicks"),
    State("pergunta", "value"),
    State("contexto", "data"),
    prevent_initial_call=True,
)
def buscar(_n_clicks, pergunta, contexto):
    return f"{pergunta}: {bool(contexto)}"
```

No painel Calango, pergunta, histórico e contexto são `State` no callback do
chat. Os disparadores são botão de envio, limpeza, cidade, cultura e modo.

### Múltiplas entradas e múltiplas saídas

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
def atualizar(codigo, cultura, n_clicks, versao):
    ...
```

A função real usa os IDs nesta ordem e retorna três valores. A quantidade e
a ordem dos resultados precisam coincidir com os `Output`.

Exemplo de retorno:

```python
return area_visual, contexto, snapshot_assinado
```

Se uma saída não pode ser alterada:

```python
return no_update, contexto, snapshot
```

`no_update` preserva o valor atual dessa propriedade. Ele não deve ser usado
para ocultar uma falha que deveria informar o usuário.

`PreventUpdate` é uma exceção que interrompe todas as atualizações do callback:

```python
from dash.exceptions import PreventUpdate

if codigo is None:
    raise PreventUpdate
```

Use `no_update` quando apenas algumas saídas devem permanecer intactas e
`PreventUpdate` quando nenhuma saída deve ser aplicada.

## Identificando o disparador

Com vários `Input`, `ctx.triggered_id` identifica o componente que causou a
chamada e `ctx.triggered_prop_ids` pode informar propriedades específicas.

```python
from dash import ctx

@app.callback(
    Output("status", "children"),
    Input("cidade", "value"),
    Input("cultura", "value"),
    Input("atualizar", "n_clicks"),
)
def status(cidade, cultura, n_clicks):
    print(ctx.triggered_id)
    print(ctx.triggered_prop_ids)
    return f"Último disparador: {ctx.triggered_id}"
```

Saída ilustrativa após mudar a cidade:

```text
cidade
{"cidade.value": 3509502}
```

No callback do PDF do projeto, `ctx.triggered_id == "download-pdf"` decide
como validar o token assinado.

## Padrão de callback do painel

Trecho real de atualização em `dashboard/app.py`:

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
def atualizar(codigo, cultura, _n_clicks, _versao):
    ...
```

O callback valida UF, município e cultura; consulta clima pela API; busca
base estadual e produtiva; monta contexto; cria gráficos; assina o snapshot
do relatório e atualiza Stores.

Se cidade ou cultura estiver vazia, devolve instrução e limpa os Stores.
Se o cadastro não existir, informa a necessidade de cadastrá-lo.
Se a consulta falhar, mostra mensagem controlada e não preserva dados antigos
como dados atuais.

## Callback do chat

No Calango, o chat usa uma configuração detalhada:

```python
@app.callback(
    Output("historico-chat", "data"),
    Output("mensagens-chat", "children"),
    Output("resposta", "children"),
    Output("pergunta", "value"),
    Input("perguntar", "n_clicks"),
    Input("limpar-chat", "n_clicks"),
    Input("filtro-cidade", "value"),
    Input("filtro-cultura", "value"),
    Input("chat-modo", "value"),
    State("pergunta", "value"),
    State("contexto", "data"),
    State("historico-chat", "data"),
    State("filtro-uf", "value"),
    prevent_initial_call=True,
)
def perguntar(...):
    ...
```

A função decide se o disparador foi limpar, enviar ou mudar filtros. Antes
da chamada ao agente:

1. valida o modo `clima` ou `seguro`;
2. verifica cidade e cultura;
3. confirma que o contexto pertence à seleção atual;
4. valida pergunta não vazia;
5. chama LangChain/Groq ou o módulo local de seguro;
6. atualiza histórico e componentes visuais.

O callback não autentica o usuário nem impede acesso a dados por outros
processos. O painel deve ficar em rede local ou atrás de um mecanismo de
autorização.

## Callback do cadastro

O cadastro usa dropdown encadeado:

```python
@app.callback(
    Output("cadastro-cidade", "options"),
    Input("cadastro-uf", "value"),
)
def cidades_da_uf(uf):
    return [
        {"label": item.nome, "value": item.codigo_ibge}
        for item in catalogo(UF_DB)
        if item.uf == uf
    ]
```

O callback de salvar valida UF, município e cultura; cria o fluxo Prefect;
executa o cadastro; escreve a base SQLite; incrementa `cadastro-versao`; e
informa sucesso ou erro.

`cadastro-versao` funciona como sinal de invalidação. Os callbacks que dependem
dele recalculam filtros, contexto e dados após uma nova cidade ou cultura.

## Callbacks encadeados

O Dash permite que uma saída de callback seja entrada de outro callback.
Em relação ao projeto:

```text
cadastro-uf.value
  -> opções cadastro-cidade

cadastro-versao.data
  -> opções de cidades/culturas
  -> atualização dos dados
  -> contexto do chat
```

O encadeamento facilita filtros consistentes, mas pode causar requisições
adicionais. Cada callback deve lidar com `None`, valor temporariamente
incompatível e componente ainda não criado.

`ctx.triggered_id` ajuda a evitar processar um botão não acionado em callbacks
com várias entradas.

## `prevent_initial_call`

Por padrão, callbacks podem executar na inicialização. Isso é adequado para
preencher dados iniciais, mas inconveniente para botões de ação ou downloads.

```python
@app.callback(
    Output("resultado", "children"),
    Input("executar", "n_clicks"),
    prevent_initial_call=True,
)
def executar(n_clicks):
    return "Executado"
```

A opção evita uma execução antes da primeira interação do usuário. Ela não
impede callback disparado por mudança posterior de entrada.

## `running`

Para operações longas, `running` define propriedades temporárias enquanto o
callback está executando:

```python
@app.callback(
    Output("resultado", "children"),
    Input("executar", "n_clicks"),
    running=[
        (Output("executando", "data"), True, False),
        (Output("executar", "disabled"), True, False),
    ],
)
def executar(n_clicks):
    return "Concluído"
```

No painel real, `running` mostra o estado do chat e desabilita a ação pelo
tempo da chamada.

## Atualização parcial com `Patch`

`Patch` permite modificar uma parte da saída sem reconstruir toda a estrutura.
Em aplicações Dash 3, ele pode modificar uma propriedade do layout ou de
listacomponentes.

```python
from dash import Patch

patch = Patch()
patch["mensagem"].append(html.P("Nova mensagem"))
```

O projeto não depende de `Patch` atualmente. Os callbacks retornam componentes
completos ou `no_update`, padrão mais fácil de validar nesta versão.

## Callback no navegador: `clientside_callback`

`clientside_callback` executa JavaScript no navegador em vez de chamar Python:

```javascript
function(valor) {
    return "Você digitou: " + valor;
}
```

```python
from dash import clientside_callback, Input, Output

clientside_callback(
    """
    function(valor) {
        return "Você digitou: " + (valor || "");
    }
    """,
    Output("saida-js", "children"),
    Input("entrada-js", "value"),
)
```

Use somente quando não requer dados seguros ou lógica Python. Operações
climáticas, banco, agente e PDF permanecem no servidor; JavaScript pode apenas
formatar ou manipular conteúdo já enviado.

## Componentes dinâmicos e IDs

Em layouts dinâmicos, componentes podem não existir no momento de inicialização.
`create_app` usa `suppress_callback_exceptions=True` e callbacks verificam
entradas antes de usá-las.

Boas práticas:

- use um ID único dentro de cada layout ativo;
- valide `component_id` e propriedade antes de criar componentes;
- não expõe dados sensíveis em `dcc.Store` do navegador;
- não use HTML do usuário diretamente em `children`;
- para listas dinâmicas, use IDs completos com `ALL`, `MATCH` ou IDs indexados.

Exemplo de componente indexado:

```python
html.Button("Abrir", id={"tipo": "abrir", "indice": 1})
```

O callback pode usar padrões `ALL` e `MATCH` quando necessário. O projeto atual
usa IDs estáticos em vez de pattern-matching.

## Validação e tratamento de erros

Um callback deve separar entradas ausentes de falha de serviço:

```python
if codigo is None or cultura is None:
    return html.P("Selecione município e cultura."), None, None

try:
    dados = consultar_clima(latitude, longitude)
except Exception:
    logger.exception("Falha ao consultar clima")
    return html.P("Não foi possível consultar o clima."), None, None
```

No código real, exceções específicas são registradas e transformadas em
mensagens controladas para HTTPX, Groq, Prefect e Playwright.

Não use catch amplo para transformar falha em dados fictícios. Um erro deve
limpar ou invalidar o contexto antigo para não misturar cidade anterior com
cidade nova.

## Atualização dos dados no Calango Agro

O fluxo principal é:

```text
alteração de cidade/cultura/versão de cadastro
  -> callback atualizar
  -> validação da seleção
  -> consulta da API climática
  -> leitura da base SQLite
  -> cálculo de média e desvio
  -> criação dos gráficos Plotly
  -> criação dos cards e alertas
  -> montagem do contexto do chat
  -> assinatura do snapshot do relatório
  -> atualização dos componentes HTML
```

O callback recebe o município pelo código IBGE e a cultura pelo nome. Ele
consulta dados atuais e previsão; compara indicadores quando disponíveis;
monta os gráficos; atualiza o texto dos cards; limpa ou cria o contexto do
agente; e assina o recorte usado no relatório.

O estado anterior não é considerado válido quando a seleção muda. Se o código
da cidade ou cultura não corresponda ao contexto armazenado, o chat deve
bloquear ou atualizar o contexto antes de chamar o agente.

## Estrutura da página Calango

`criar_app` monta o layout principal em seções:

| Área | Componentes principais |
|---|---|
| Cabeçalho | título, descrição e ações. |
| Filtros | UF, município, cultura e atualização. |
| Indicadores | temperatura, chuva, vento e status. |
| Gráficos | temperatura, chuva, vento e produtividade. |
| Mapa | Plotly ou Folium/NASA em container. |
| Riscos | limites, níveis e tabela diária. |
| Chat | modo, histórico, pergunta e resposta. |
| Cadastro | popup/modal, UF, município, cultura e seguro simulado. |
| Relatório | botão, estado, download e contexto assinado. |

O modal de cadastro é um componente Dash que é aberto pela interação do
usuário e fechado pelos callbacks. Os dados cadastrados são persistidos no
SQLite e invalidados pela versão de cadastro.

## Responsividade e estilos

O Dash não transforma layouts automaticamente em design responsivo. A página
usa classes CSS, folhas de estilo e propriedades `style`. O projeto mantém
CSS em `dashboard/assets`, mas o diretório exato deve ser confirmado no
servidor criado.

Exemplo:

```python
html.Div(
    dcc.Graph(...),
    className="chart-card",
    style={"width": "100%", "minHeight": "300px"},
)
```

`style` usa propriedades CSS em sintaxe Python, como `minHeight`; `className`
permite classes completas em CSS. Valores dinâmicos devem ser tratados como
dados, não como HTML/CSS do usuário.

## Segurança

Dash e DCC não fornecem autenticação por si só. Para aplicação local:

- vincule o servidor a `127.0.0.1`;
- não publique a aplicação sem controle de acesso;
- não coloque chaves em `dcc.Store`, código cliente ou HTML;
- use `escape` ao converter texto não confiável em HTML;
- valide origem, usuário e parâmetros antes de executar ações;
- não use `suppress_callback_exceptions=True` como substituto de IDs corretos.

## Execução como aplicação Python

O `main` do projeto define banco, filtros iniciais e servidor:

```python
def main() -> None:
    load_dotenv(ROOT / ".env", override=False)
    app = criar_app()
    app.run(
        host="127.0.0.1",
        port=8050,
        debug=False,
    )

if __name__ == "__main__":
    main()
```

No Docker, o serviço usa publicação diferente conforme Compose e rede interna.
Sem Docker, a página fica em `http://127.0.0.1:8050`.

## Implantação em produção

Uma aplicação Dash pode ser executada por um servidor WSGI compatível por meio
de `app.server`. Fluxos lentos não devem bloquear o servidor Web em processo
síncrono. A implantação real deve incluir:

- servidor de processos com múltiplos workers;
- timeout e limite de tarefas;
- proxy reverso;
- autenticação/autorização;
- TLS;
- variáveis de ambiente e segredo externo;
- healthcheck;
- logs sem conteúdo sensível;
- persistência compartilhada;
- isolamento de cache e workers;
- monitoramento de concorrência e memória.

Prefect executa jobs longos no projeto; o callback deve iniciar ou consultar
o flow e não executar toda a produção de PDF dentro da thread do Dash.

## APIs principais da biblioteca

| API | Assinatura didática | Função |
|---|---|---|
| `Dash` | `Dash(name, **kwargs)` | Cria aplicação e servidor. |
| `app.layout` | componente ou callable | Define a árvore da página. |
| `app.callback` | `@app.callback(*outputs, *inputs, *states, **options)` | Registra callback Python. |
| `callback` | `@callback(*outputs, *inputs, *states)` | Versão importada diretamente. |
| `Input` | `Input(id, property)` | Registra propriedade disparadora. |
| `Output` | `Output(id, property)` | Registra propriedade atualizável. |
| `State` | `State(id, property)` | Lê valor sem disparar callback. |
| `ctx` | objeto global do callback | Identifica componente/propriedade acionadora. |
| `no_update` | objeto singleton | Preserva uma saída específica. |
| `PreventUpdate` | exceção | Cancela todas as saídas. |
| `dcc.Store` | componente | Guarda JSON temporário no navegador. |
| `dcc.Graph` | componente | Renderiza figura Plotly. |
| `dcc.Download` | componente | Recebe dados para download. |
| `send_bytes` | `send_bytes(bytes, filename)` | Produz resposta de download binária. |
| `Patch` | objeto mutável | Atualiza parte da propriedade. |
| `clientside_callback` | `(JavaScript, output, inputs)` | Executa callback no navegador. |
| `ALL` / `MATCH` | padrão de ID | Endereça grupos de componentes dinâmicos. |

## Erros comuns

| Sintoma | Causa comum | Correção |
|---|---|---|
| `Duplicate callback outputs` | Duas funções atualizam a mesma propriedade. | Consolidar saída ou remover o callback duplicado. |
| `Callback failed` | Exceção no servidor ou retorno incompatível. | Registrar logs e testar cada saída. |
| `Invalid callback return value` | Falta uma saída ou tipo não esperado. | Retornar um valor por `Output` na mesma ordem. |
| `Callback not fired` | Componente ausente ou ID/propriedade incorreta. | Conferir layout e nome exato. |
| `Circular callback` | Saída vira sua própria entrada sem controle. | Introduzir Store, condição ou callback intermediário. |
| Dados antigos reaparecem | Falha não limpa contexto anterior. | Invalidar Store e contexto ao mudar seleção. |
| Callback executado na inicialização | Falta `prevent_initial_call` em ação. | Habilitar opção em botão/download. |

## Referência do projeto

- Aplicação: `dashboard/app.py`
- Funções climáticas: `dashboard/servicos.py`
- Página detalhada: [Painel Calango Agro](../dashboard.md)
- Código Plotly usado no painel: [Plotly](plotly.md)
- Mapas: [Folium](folium.md), [Branca](branca.md)
- Orquestração do relatório: [Prefect](prefect.md)

## Documentação oficial

Consulte a documentação oficial e a API das classes usada nesta página:

- Dash: https://dash.plotly.com/
- Dash callback: https://dash.plotly.com/basic-callbacks
- Core Components: https://dash.plotly.com/dash-core-components
- HTML Components: https://dash.plotly.com/dash-html-components
- Dash in production: https://dash.plotly.com/deployment
