# Plotly

## O que é e para que serve

Plotly constrói gráficos interativos como estruturas Python serializáveis.
O painel utiliza `graph_objects` para séries de clima, vento, rendimento e mapa.

## Funcionalidades e APIs principais

| API | Para que serve | Uso neste projeto |
|---|---|---|
| `go.Figure(...)` | Cria a figura, contendo uma lista de traces e um layout. | Cria os gráficos do painel e do PDF. |
| `go.Bar(...)` | Representa valores como barras, adequado para precipitação e séries anuais. | Chuva e rendimento estadual. |
| `go.Scatter(...)` | Representa pontos/linhas; `mode` escolhe marcadores, linhas ou ambos. | Temperatura e vento ao longo dos dias. |
| `figure.add_trace(...)`, `add_bar(...)`, `add_scatter(...)` | Inclui uma série na figura. | Combina variáveis em um único gráfico. |
| `figure.update_layout(...)` | Configura título, eixos, legenda, dimensões e layout. | Eixo secundário para temperatura ou chuva. |
| `figure.to_dict()` / `figure.to_json()` | Serializa a figura para inspecionar, transportar ou renderizar. | O PDF recebe a representação JSON. |
| `dcc.Graph(figure=...)` | Integra uma figura Plotly ao layout Dash. | Exibe gráficos reativos no navegador. |

Cada trace associa vetores `x` e `y`; precisam ter comprimentos compatíveis.
Valores ausentes continuam ausentes, não são transformados silenciosamente em
zero. Uma figura pode combinar mais de um trace, por exemplo precipitação em
barras e temperatura em linha. O projeto usa `graph_objects`, que permite
configurar explicitamente cada trace e eixo.

## Exemplo didático

```python
import plotly.graph_objects as go

figura = go.Figure(go.Bar(x=[2023, 2024], y=[3000, 3200]))
figura.update_layout(title="Exemplo de rendimento", yaxis_title="kg/ha")
print(figura.data[0].type)
print(list(figura.data[0].x))
print(list(figura.data[0].y))
```

**Saída:**

```text
bar
[2023, 2024]
[3000, 3200]
```

Os números são fictícios. `to_dict()` permite inspecionar a figura sem abrir
uma janela; em Dash use `dcc.Graph(figure=figura)`.

## No projeto

Trecho de `grafico_produtividade`, em `dashboard/app.py`:

```python
figure = go.Figure(
    go.Bar(
        x=[row["ano"] for row in registros],
        y=[row["rendimento"] for row in registros],
        marker_color="#39815c",
    )
)
```

Os anos e rendimentos vêm dos registros da UF e cultura selecionadas; não são
previsões municipais. O PDF transforma as figuras em JSON para renderização.
O código percorre a lista `registros` para formar os eixos: cada `ano` vira
uma categoria de X e cada `rendimento` o valor de Y. `marker_color` padroniza
a apresentação; o título e a unidade do eixo são definidos depois em
`update_layout`. A figura é entregue ao Dash como `dcc.Graph`.

Exemplo de composição de duas séries com eixos separados:

```python
figura = go.Figure()
figura.add_trace(go.Bar(x=["Hoje", "Amanhã"], y=[2, 4], name="Chuva (mm)"))
figura.add_trace(
    go.Scatter(x=["Hoje", "Amanhã"], y=[24, 26], name="Temperatura (°C)", yaxis="y2")
)
figura.update_layout(
    yaxis2={"overlaying": "y", "side": "right"},
    legend={"orientation": "h"},
)
print(len(figura.data), [trace.type for trace in figura.data])
print(figura.layout.yaxis2.overlaying)
```

**Saída:**

```text
2 ['bar', 'scatter']
y
```

Os dados são didáticos. No relatório, figuras são renderizadas pelo
navegador; a serialização JSON da figura não é uma imagem estática. A
integração do projeto incorpora o JavaScript Plotly ao HTML do PDF para não
depender de uma CDN para o código da biblioteca.

[Documentação oficial](https://plotly.com/python/).

## Gráficos Express, traces e eixos

`plotly.express` (`px`) oferece funções de alto nível que aceitam colunas de
um `DataFrame`, como `px.line`, `px.bar` e `px.scatter`. Cada função devolve
um `Figure`; depois é possível ajustar o mesmo objeto com `update_layout`,
`update_traces`, `update_xaxes` e `update_yaxes`.

```python
import pandas as pd
import plotly.express as px

dados = pd.DataFrame({
    "dia": ["seg", "ter", "qua"],
    "temperatura": [24, 26, 23],
    "chuva": [0, 4, 1],
})
figura = px.line(
    dados, x="dia", y="temperatura", markers=True,
    labels={"dia": "Dia", "temperatura": "Temperatura (°C)"},
    title="Temperatura diária",
)
figura.update_traces(line={"color": "#39815c"})
print(figura.data[0].type, list(figura.data[0].y))
```

```text
scatter [24, 26, 23]
```

Plotly Express representa a série como um trace `scatter`; `markers=True`
adiciona marcadores e `labels` define os rótulos visíveis. O exemplo é local e
não busca dados meteorológicos.

### Compor e estilizar traces

`go.Scatter` pode desenhar uma linha (`mode="lines"`), pontos (`"markers"`) ou
ambos (`"lines+markers"`). `go.Bar` cria barras; `add_trace` acrescenta uma
série; `update_traces` aplica propriedades a traces existentes. Para uma
variável com escala diferente, `yaxis="y2"` associa o trace a um segundo eixo.

```python
import plotly.graph_objects as go

figura = go.Figure()
figura.add_trace(go.Bar(x=["Hoje", "Amanhã"], y=[2, 4], name="Chuva (mm)"))
figura.add_trace(go.Scatter(
    x=["Hoje", "Amanhã"], y=[24, 26],
    mode="lines+markers", name="Temperatura (°C)", yaxis="y2",
))
figura.update_layout(
    yaxis={"title": "Chuva (mm)"},
    yaxis2={"title": "Temperatura (°C)", "overlaying": "y", "side": "right"},
)
print(len(figura.data), figura.layout.yaxis2.side)
```

```text
2
right
```

`overlaying="y"` compartilha a área de desenho; `side="right"` posiciona a
segunda escala. As barras e a linha continuam sendo duas séries independentes.

### Layout, interação e exportação

`update_layout` define `title`, `height`, `margin`, `legend` e `template`.
`update_xaxes`/`update_yaxes` personalizam eixos e `hovertemplate` controla
o texto do tooltip. `Figure.to_dict()` e `Figure.to_json()` inspecionam os
dados serializáveis; `Figure.write_html()` salva um documento interativo.
`Figure.write_image()` produz imagem estática quando o ambiente tem um
renderer compatível configurado. No Dash, passe a figura a `dcc.Graph`; no
relatório deste projeto, a figura é serializada e renderizada pelo navegador.

```python
figura.update_layout(
    template="plotly_white",
    legend={"orientation": "h", "y": -0.2},
    margin={"l": 45, "r": 30, "t": 55, "b": 50},
)
html_interativo = figura.to_html(full_html=False, include_plotlyjs="cdn")
print("Temperatura diária" in html_interativo, len(figura.data))
```

**Saída esperada:** `True 1`. O HTML acima aponta para o JavaScript via CDN;
para relatórios offline, inclua o bundle local com `include_plotlyjs=True` ou
use a estratégia de incorporação adotada pelo módulo PDF.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Plotly: visão de API

Cria figuras JSON declarativas compostas por traces e layout.

Uma figura tem `data` e `layout`. Cada trace representa uma série. O layout controla títulos, eixos, legendas e margens. `graph_objects` oferece controle explícito; Plotly Express cria a mesma estrutura a partir de dados tabulares.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

`dashboard/app.py` cria séries para clima, vento e produtividade e serializa figuras para o HTML do relatório.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `go.Figure` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `go.Scatter` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `go.Bar` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `go.Heatmap` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `go.Layout` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `update_layout` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `update_traces` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `add_trace` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_dict` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_html` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `write_html` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `px.line` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `px.bar` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `px.scatter` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import plotly.graph_objects as go

fig = go.Figure()
fig.add_trace(go.Scatter(x=["Hoje","Amanhã"], y=[24,26],
                         mode="lines+markers", name="°C"))
fig.update_layout(title="Temperatura", template="plotly_white")
print(fig.data[0].mode, list(fig.data[0].y), fig.layout.title.text)

```

Saída esperada:

```text
lines+markers [24, 26] Temperatura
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

print(version("plotly"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
