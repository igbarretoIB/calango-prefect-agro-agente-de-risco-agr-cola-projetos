# Módulo Dash: `dashboard.app`

Esta página é a referência de implementação do módulo que constrói a
interface. A explicação funcional da página completa — componentes, filtros,
callbacks, atualizações e saídas — permanece em
[Painel Calango Agro: funcionamento com Dash](dashboard.md).

## Responsabilidades do módulo

`dashboard.app` cria o objeto Dash, define o layout e registra callbacks dentro
de `criar_app`. Os helpers no nível do módulo constroem cartões, gráficos,
mapas e mensagens; os callbacks coordenam cadastro, filtros, consulta, chat e
download do relatório.

| Parte | Responsabilidade | Resultado na interface |
|---|---|---|
| `criar_app` | Cria a aplicação, layout e callbacks. | Página Dash pronta para servir. |
| `painel_risco`, `previsao_semana` | Formata risco e previsão recebidos no contexto. | Cartões e tabelas de previsão. |
| `grafico_clima`, `grafico_vento`, `grafico_produtividade` | Constroem figuras `plotly.graph_objects`. | Gráficos em `dcc.Graph`. |
| `grafico_mapa`, `mapa_nasa_html` | Criam o mapa interativo e a alternativa de tiles NASA. | Mapa e marcador municipal. |
| `visualizacoes` | Reúne as figuras para o callback e o relatório. | Mapa, clima, vento e rendimento na ordem esperada. |
| Callbacks locais | Atualizam opções, contexto, componentes e downloads. | Saída reativa à seleção e às ações. |

## Árvore da página e componentes

O layout é uma árvore de componentes Python convertida pelo Dash em elementos
HTML. O navegador envia eventos de propriedades ao servidor; o servidor
executa callbacks e devolve novas propriedades para atualização da árvore.

| Grupo do layout | Componentes | Dados/efeito |
|---|---|---|
| Cabeçalho e status | `html.Header`, títulos, mensagens de carregamento/erro. | Identidade do painel e estado da consulta. |
| Cadastro | `dcc.Dropdown`, campos de código/cultura e botão. | Registra ou atualiza município na base local. |
| Filtros | `dcc.Dropdown` para UF, município e cultura; botão de atualização. | Seleções encadeadas e recarga explícita do contexto. |
| Cartões e tabelas | `html.Section`, `html.Div`, listas/tabelas. | Clima corrente, desvios estaduais, produtividade e alertas simulados. |
| Gráficos | `dcc.Graph`. | Figuras Plotly para clima, vento, rendimento e mapa. |
| Mapa NASA | `html.Iframe`. | HTML Leaflet criado pelo Folium, separado do mapa Plotly. |
| Chat | `dcc.Textarea`, botões, `dcc.Store`. | Envia pergunta no modo clima ou seguro simulado. |
| Relatório | `html.Button`, `dcc.Download`, indicador de execução. | Recebe o PDF criado sob demanda. |

`dcc.Store` mantém estado temporário no navegador e não substitui SQLite,
sessão autenticada ou armazenamento compartilhado. O token do relatório é
assinado pelo servidor antes de ser usado para recuperar o snapshot. Não
coloque chaves ou segredos em propriedades de componentes visíveis ao cliente.

Fluxo de seleção dependente:

```text
UF cadastrada -> municípios dessa UF -> culturas com dados naquela UF
               -> seleção válida -> consulta /v1/weather e contexto local
```

Uma mudança de UF recalcula as opções de município/cultura; uma seleção
anterior que deixou de existir é descartada ou substituída pela opção padrão
válida. O callback não conserva silenciosamente uma combinação inválida.

## Exemplo do contrato de um callback

O callback `atualizar` recebe a cidade e a cultura como entradas de filtro,
e atualiza três propriedades:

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

Os `Input`s disparam o callback. Os três valores retornados devem respeitar a
ordem dos `Output`s: conteúdo visual, contexto corrente e token assinado para
o relatório. Sem seleção válida, a saída é uma instrução e os dois estados
são limpos. Após uma consulta bem-sucedida, o conteúdo é atualizado e o
contexto fica disponível para o chat e o PDF.

**Saída ilustrativa após carregar os dados:**

```text
Dados carregados
Temperatura atual: 26.4 °C
Vento atual: 12.0 km/h
Chuva prevista 7 dias: 18.5 mm
```

Os valores são demonstrativos; os dados mostrados na aplicação vêm da
resposta da API climática e da referência estadual selecionada.

## Responsabilidades e atualização de callbacks

O callback recebe propriedades `Input` na ordem declarada; `State` é lido
somente quando outro `Input` aciona a execução. `Output` identifica as
propriedades alteradas. Para múltiplas saídas, os valores retornados devem
permanecer na mesma ordem. `prevent_initial_call=True` evita execuções
prematuras em ações que requerem clique.

| Ação/callback | Entradas que iniciam | Saídas observáveis |
|---|---|---|
| Opções de cadastro | UF escolhida no formulário. | Lista de municípios e culturas disponíveis. |
| Salvar cadastro | Clique de salvar e formulário validado. | Mensagem de sucesso/erro e versão do cadastro. |
| Atualizar filtros | UF ou versão do cadastro alterada. | Opções válidas de município e cultura. |
| Verificar disponibilidade | Cidade/cultura alterada. | Estado do botão, status e indicação de dados disponíveis. |
| Atualizar contexto | Município/cultura, clique ou cadastro alterado. | Cartões, gráficos, mapa, contexto serializável e token do relatório. |
| Trocar mapa | Tipo de mapa ou ação de seleção. | Visibilidade da figura Plotly ou iframe Folium. |
| Gerar relatório | Clique de download e snapshot assinado. | Mensagem de execução e bytes no `dcc.Download`. |
| Conversar | Enviar/limpar, modo e seleção. | Histórico, resposta e status de execução. |

**Estados representativos:**

```text
Sem cidade/cultura: orientação para cadastrar e selecionar; gráficos vazios.
Consulta concluída: cartões e gráficos do recorte atualizado; Stores preenchidos.
Consulta falhou: erro explícito; contexto anterior não é apresentado como atual.
```

O código usa `no_update` para preservar uma saída específica e `None` para
limpar stores/conteúdo quando a lógica assim determina. Isso evita que dados
anteriores pareçam pertencer à seleção nova. `running` pode desabilitar ou
marcar controles durante uma operação; não é uma estratégia de retry.

## Gráficos, dados e mapa

O callback de atualização monta o conteúdo com clima da API, observações
históricas, referência estadual e produtividade. `grafico_clima` combina
precipitação em barras e temperaturas em linhas/eixo secundário;
`grafico_vento` mostra a série de vento; `grafico_produtividade` apresenta
registros estaduais por ano. Cada gráfico é uma `go.Figure` entregue como
`dcc.Graph(figure=...)`.

O mapa interativo é uma figura Plotly e respeita as coordenadas do município.
O modo NASA é outro documento: `mapa_nasa_html` usa Folium, Branca e tiles
históricos, exibidos em `html.Iframe`. A camada histórica não é observação
atual da lavoura. Se o provedor de tiles não responder, o aviso é exibido no
iframe; os demais gráficos continuam sendo callbacks Dash.

Na atualização do contexto, o fluxo é:

1. Validar identificadores e seleção cadastrada.
2. Consultar a API climática interna com latitude/longitude.
3. Montar histórico, previsão, desvios estaduais e valores de produtividade.
4. Construir cartões, tabelas, alertas simulados e figuras.
5. Atualizar contexto do chat, snapshot do relatório e componentes visuais.

Os alertas não são recomendação agronômica nem apólice real. A referência de
produtividade é estadual; não deve ser apresentada como previsão municipal.

## Modos do chat e geração de relatório

O callback de conversa valida pergunta, cidade, cultura e modo. No modo clima,
LangChain/Groq responde com o contexto carregado; no modo seguro, a regra local
classifica limites demonstrativos. Trocar seleção ou modo reinicia o histórico
temporário para evitar misturar contextos. Falhas de configuração do agente
geram uma mensagem compreensível e não uma resposta fabricada.

O callback de PDF valida token, filtros e contexto antes de invocar
`dashboard.fluxo_relatorio`. O arquivo é entregue por `dcc.Download`; a
implementação de HTML, tabelas e impressão está detalhada em
[Construção HTML e PDF](construcao_pdf.md), e o fluxo ponta a ponta em
[Geração do relatório PDF](relatorio_pdf.md).

## Localizar os callbacks e os componentes reais

Os callbacks são definidos dentro de `criar_app`, portanto não aparecem como
funções globais independentes na extração automática de docstrings. A página
[Painel Calango Agro](dashboard.md) documenta cada callback por seus Inputs,
States, Outputs e resultado. O código-fonte gerado abaixo inclui a construção
do layout e o registro dos callbacks:

::: dashboard.app
    options:
      members:
        - criar_app

## Referência dos helpers reutilizáveis

::: dashboard.app
    options:
      members:
        - painel_risco
        - previsao_semana
        - grafico_mapa
        - mapa_nasa_html
        - grafico_clima
        - grafico_vento
        - grafico_produtividade
        - visualizacoes
