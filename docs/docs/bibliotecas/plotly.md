# Plotly

## O que é e para que serve

Plotly constrói gráficos interativos como estruturas Python serializáveis.
O painel utiliza `graph_objects` para séries de clima, vento, rendimento e mapa.

## Funcionalidades

`go.Figure` reúne traces; `go.Bar` e `go.Scatter` representam dados, e
`update_layout` configura títulos, eixos e legendas. Os componentes
`dcc.Graph` do Dash exibem essas figuras.

## Exemplo didático

```python
import plotly.graph_objects as go

figura = go.Figure(go.Bar(x=[2023, 2024], y=[3000, 3200]))
figura.update_layout(title="Exemplo de rendimento", yaxis_title="kg/ha")
print(figura.to_dict()["data"][0]["y"])
```

Os números são fictícios. `to_dict()` permite inspecionar os dados sem abrir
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

[Documentação oficial](https://plotly.com/python/).
