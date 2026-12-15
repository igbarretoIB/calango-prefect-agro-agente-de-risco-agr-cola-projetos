# GeoPandas

## O que é e para que serve

GeoPandas estende estruturas tabulares com colunas de geometria e sistemas
de referência espacial. É uma dependência geográfica usada pelo geobr e
importada diretamente nos testes municipais.

## Funcionalidades

`GeoDataFrame` associa atributos a geometrias; `set_crs` ou o argumento `crs`
identificam o sistema, e `to_crs` reprojeta as coordenadas.

## Exemplo didático

```python
import geopandas as gpd
from shapely.geometry import Point

dados = gpd.GeoDataFrame({"nome": ["A"]}, geometry=[Point(-43.94, -19.92)], crs="EPSG:4326")
projetado = dados.to_crs("EPSG:5880")
print(projetado.crs)
```

O ponto é ilustrativo; a projeção transforma suas coordenadas e não modifica a
localização real. Distâncias e áreas exigem um CRS adequado.

## No projeto

Em `src/municipios.py`, o retorno do geobr é filtrado e reprojetado:

```python
return cidade.to_crs("EPSG:5880").geometry
```

Os testes em `src/test_municipios_indicadores.py` importam `geopandas as gpd`
para construir geometrias controladas sem depender de um download real.
