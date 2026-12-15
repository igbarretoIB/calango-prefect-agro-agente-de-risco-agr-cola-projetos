# Folium

## O que é e para que serve

Folium gera mapas Leaflet em HTML a partir de objetos Python. O Calango usa
Folium no mapa de satélite histórico NASA, separado do mapa Plotly de ruas.

## Funcionalidades

`Map` define centro e zoom, `TileLayer` adiciona imagens e `Marker` ou `GeoJson`
acrescentam informações geográficas. O HTML só carrega imagens remotas quando
há acesso ao provedor.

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
