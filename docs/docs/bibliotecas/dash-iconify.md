# dash-iconify

## O que é e para que serve

`dash-iconify` disponibiliza ícones Iconify como componentes Dash. No projeto,
os ícones acompanham textos e não substituem nomes acessíveis dos controles.

## Funcionalidades

`DashIconify` recebe o identificador do ícone e sua largura; pode ser
combinado com elementos `html` e atributos de acessibilidade.

## Exemplo didático

```python
from dash import html
from dash_iconify import DashIconify

botao = html.Button([DashIconify(icon="solar:refresh-bold", width=20), "Atualizar"])
```

O ícone é visual; o texto identifica a ação para quem utiliza leitores de tela.
Para exibi-lo, inclua `botao` em um layout Dash.

## No projeto

Trecho de `dashboard/app.py`:

```python
return html.Span(
    DashIconify(icon=f"{ICONE}{nome}", width=tamanho),
    className="ui-icon",
    **{"aria-hidden": "true"},
)
```

`ICONE` é o prefixo `solar:`; o wrapper oculta o desenho decorativo da árvore
de acessibilidade, enquanto o texto do controle permanece disponível.
