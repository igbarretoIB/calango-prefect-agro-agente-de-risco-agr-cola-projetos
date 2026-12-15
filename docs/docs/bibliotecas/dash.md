# Dash

## O que é e para que serve

Dash é um framework Python para construir aplicações web reativas. O servidor
descreve componentes e relaciona interações a funções Python chamadas callbacks.
No Calango Agro, ele implementa filtros, cadastro, mapas, chat e download do PDF.

## Funcionalidades principais

- `html` e `dcc` criam, respectivamente, elementos HTML e componentes interativos.
- `Input`, `State` e `Output` descrevem os dados que acionam um callback, os
  estados lidos sem acioná-lo e as propriedades atualizadas.
- `dcc.Store` mantém dados no navegador; isso não é um banco seguro.

## Exemplo didático

```python
from dash import Dash, Input, Output, dcc, html

app = Dash(__name__)
app.layout = html.Div([
    dcc.Input(id="nome", value="Calango"),
    html.P(id="mensagem"),
])

@app.callback(Output("mensagem", "children"), Input("nome", "value"))
def apresentar(nome):
    return f"Olá, {nome}!"

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8050, debug=False)
```

Ao alterar o campo, o Dash chama `apresentar` e substitui o texto do parágrafo.
Execute apenas se a porta estiver livre; use Ctrl+C para encerrar.

## No projeto

Trecho de `dashboard/app.py`, dentro de `criar_app`:

```python
app = Dash(__name__, title="Calango Agro", suppress_callback_exceptions=True)
```

`suppress_callback_exceptions` permite validar componentes inseridos
dinamicamente. Os callbacks fazem validações próprias; por exemplo, o relatório
confere a assinatura e a seleção antes de montar o PDF. O painel não possui
autenticação e deve permanecer protegido por rede local.

[Documentação oficial](https://dash.plotly.com/).
