# Folium

## O que é e para que serve

Folium gera mapas Leaflet em HTML a partir de objetos Python. O Calango usa
Folium no mapa de satélite histórico NASA, separado do mapa Plotly de ruas.

## Funcionalidades

`Map` define centro e zoom, `TileLayer` adiciona imagens e `Marker` ou `GeoJson`
acrescentam informações geográficas. O HTML só carrega imagens remotas quando
há acesso ao provedor.
`LayerControl` permite alternar camadas; `FeatureGroup` agrupa marcadores e
limites. Folium constrói um documento HTML, portanto dados inseridos em
popups ou templates precisam ser validados ou escapados antes de renderizar.

## Exemplo didático

```python
import folium

mapa = folium.Map(location=[-19.92, -43.94], zoom_start=10, tiles=None)
folium.Marker([-19.92, -43.94], tooltip="Ponto de exemplo").add_to(mapa)
documento = mapa.get_root().render()
print("HTML gerado:", "<html" in documento.lower())
```

O exemplo não inclui mosaico de fundo e não faz download de imagens.

## No projeto

Trecho de `mapa_nasa_html`, em `dashboard/app.py`:

```python
mapa = folium.Map(
    location=[latitude, longitude], zoom_start=12, tiles=None, control_scale=True
)
```

O projeto adiciona uma camada NASA Blue Marble de 2004 e o limite municipal.
O mosaico histórico não mostra o estado atual da lavoura.

Trecho real da camada de limite:

```python
folium.GeoJson(
    data=limite.__geo_interface__,
    style_function=lambda _: {"color": "#e72f31", "weight": 3, "fill": False},
).add_to(mapa)
```

`__geo_interface__` entrega a geometria no formato GeoJSON que o Folium
consegue serializar. `style_function` define o contorno sem preenchimento e
`add_to` registra a camada no mapa criado acima.

A camada de imagens também é construída no próprio `mapa_nasa_html`:

```python
imagens = folium.TileLayer(
    tiles=(
        "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
        "BlueMarble_NextGeneration/default/"
        "GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg"
    ),
    attr=(
        "NASA Global Imagery Browse Services (GIBS), "
        "Earth Science Data and Information System (ESDIS)"
    ),
    name="NASA GIBS / Blue Marble",
    max_native_zoom=8,
    max_zoom=18,
)
imagens.add_to(mapa)
```

`tiles` aponta para a camada WMTS; os marcadores `{z}`, `{y}` e `{x}` são
substituídos pelas coordenadas do tile solicitado. `max_native_zoom` indica
a resolução nativa máxima disponível; níveis maiores ampliam os tiles
existentes, não fornecem imagens mais recentes.

Uma camada adicional pode ser criada e agrupada assim:

```python
grupo = folium.FeatureGroup(name="Pontos de referência")
folium.Marker([-19.92, -43.94], tooltip="Ponto fictício").add_to(grupo)
grupo.add_to(mapa)
folium.LayerControl(collapsed=True).add_to(mapa)
```

Este exemplo não consulta nem baixa tiles. No uso real, a camada base depende
do serviço de tiles e de sua disponibilidade e termos de uso.

## APIs principais e saída

| API | Função |
|---|---|
| `folium.Map(location, zoom_start, tiles)` | Cria o mapa e define o centro/zoom inicial. |
| `folium.TileLayer(...).add_to(mapa)` | Adiciona uma camada de imagens remotas. |
| `folium.Marker(...).add_to(mapa)` | Marca uma coordenada; `tooltip` e `popup` exibem detalhes. |
| `folium.GeoJson(...).add_to(mapa)` | Desenha feições/limites representados como GeoJSON. |
| `folium.LayerControl(...).add_to(mapa)` | Permite alternar camadas disponíveis. |
| `mapa.get_root().render()` | Retorna o documento HTML do Leaflet. |

O exemplo introdutório imprime `HTML gerado: True`. Isso indica que Folium
construiu HTML; o fundo do mapa só aparecerá quando o navegador conseguir
buscar tiles. No Calango, o `html.Iframe` mostra o documento do mapa
histórico NASA, separado do mapa interativo Plotly.

## Marcadores, camadas e controles

`folium.CircleMarker` desenha um raio em pixels, adequado para destacar um
ponto independentemente do zoom; `folium.Circle` usa metros. `Popup` associa
conteúdo ao clique e `Tooltip` aparece ao passar o cursor. `FeatureGroup`
agrupa elementos que podem ser ligados/desligados por `LayerControl`.
`GeoJsonTooltip` liga propriedades de uma feição GeoJSON a campos exibidos
no mapa.

```python
import folium

mapa = folium.Map(location=[-22.9, -47.06], zoom_start=9, tiles="OpenStreetMap")
folium.CircleMarker(
    location=[-22.9, -47.06], radius=7, color="#146c43",
    fill=True, fill_opacity=0.8, tooltip="Estação ilustrativa",
).add_to(mapa)
folium.Circle(
    location=[-22.9, -47.06], radius=5000,
    color="#e7a33e", fill=False, tooltip="Raio de 5 km",
).add_to(mapa)
print(type(mapa).__name__, len(mapa._children))
```

**Resultado observável:** o mapa contém camada base e dois elementos; o
primeiro círculo tem raio visual fixo e o segundo representa cinco mil metros.
O acesso a `_children` é útil para inspeção didática, mas é atributo interno;
em aplicações, prefira compor elementos por `add_to`.

### GeoJSON com tooltip e alternância de camada

`folium.GeoJson(data=...)` aceita geometrias GeoJSON; `style_function` define
aparência por feição e `GeoJsonTooltip(fields=...)` apresenta atributos.
`LayerControl` mostra camadas nomeadas. Confirme que o CRS das coordenadas
está em longitude/latitude WGS84 antes de fornecer GeoJSON ao Folium.

```python
import folium

feicoes = {
    "type": "FeatureCollection",
    "features": [{
        "type": "Feature",
        "properties": {"municipio": "Exemplo", "uf": "MG"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[-44, -20], [-43, -20], [-43, -19], [-44, -20]]],
        },
    }],
}
mapa = folium.Map(location=[-19.7, -43.5], zoom_start=7)
folium.GeoJson(
    feicoes,
    name="Limites",
    style_function=lambda _: {"color": "#c9302c", "fillOpacity": 0.1},
    tooltip=folium.GeoJsonTooltip(fields=["municipio", "uf"]),
).add_to(mapa)
folium.LayerControl().add_to(mapa)
print("LayerControl" in mapa.get_root().render())
```

O resultado `True` confirma que o HTML contém o controle. Em dados reais, a
geometria deve ser válida e os campos de tooltip devem existir em cada feição.

### Plugins, salvamento e limites

Plugins como `Fullscreen`, `MousePosition` e `MiniMap` adicionam controles
Leaflet via `folium.plugins`. `Map.save("mapa.html")` grava o documento;
`get_root().render()` retorna a string HTML para integração em outro
componente. Nem o mapa nem as imagens de tile são rasterizados pelo Folium:
o navegador os desenha e as camadas externas dependem de rede e das políticas
do provedor de tiles.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Folium: visão de API

Converte objetos Python em mapas Leaflet em HTML.

A ordem longitude/latitude importa em APIs externas, mas `folium.Map(location=[latitude, longitude])` usa latitude primeiro. TileLayers são carregadas pelo navegador e dependem de rede. `get_root().render()` gera HTML sem rasterizar o mapa.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `mapa_nasa_html` cria mapa histórico NASA, limite municipal e aviso de tileerror.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Map` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Marker` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `CircleMarker` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Circle` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Popup` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Tooltip` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `GeoJson` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `TileLayer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `LayerControl` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `FeatureGroup` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_root` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `render` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `save` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `plugins` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import folium
m = folium.Map(location=[-19.92,-43.94], zoom_start=11, tiles=None)
folium.CircleMarker([-19.92,-43.94], radius=8, tooltip="Ponto").add_to(m)
print(len(m._children), "<html" in m.get_root().render().lower())

```

Saída esperada:

```text
2 True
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

print(version("folium"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
