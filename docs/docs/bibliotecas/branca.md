# Branca

## O que é e para que serve

Branca fornece elementos de HTML e templates usados por Folium. No projeto,
ela permite acrescentar mensagens e comportamento JavaScript ao mapa.

## Funcionalidades

`Element` adiciona conteúdo HTML; `MacroElement` e `Template` permitem gerar
scripts ligados ao ciclo de renderização do mapa.

## Exemplo didático

```python
import folium
from branca.element import Element

mapa = folium.Map(location=[-19.92, -43.94], tiles=None)
mapa.get_root().html.add_child(Element("<p>Mapa ilustrativo</p>"))
print("Mapa ilustrativo" in mapa.get_root().render())
```

O HTML do exemplo é constante. Não insira texto não confiável sem tratamento.

## No projeto

Trecho de `dashboard/app.py`, dentro de `mapa_nasa_html`:

```python
aviso = MacroElement()
mapa.add_child(aviso)
```

Essas duas linhas aparecem separadas no código: entre elas o projeto atribui
um template que registra `tileerror`. Consulte a função completa. Textos de
município são escapados pelo projeto antes de entrar em HTML.
