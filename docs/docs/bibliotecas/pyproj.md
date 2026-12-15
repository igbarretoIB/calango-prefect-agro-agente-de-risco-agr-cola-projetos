# pyproj

## O que é e para que serve

pyproj fornece transformações cartográficas usando a biblioteca PROJ.
No Calango, é importado nos testes geoespaciais para verificar coordenadas.

## Funcionalidades

`Transformer.from_crs` define a transformação entre sistemas de referência;
`always_xy=True` fixa a ordem longitude, latitude para coordenadas geográficas.

## Exemplo didático

```python
from pyproj import Transformer

conversor = Transformer.from_crs("EPSG:4326", "EPSG:5880", always_xy=True)
x, y = conversor.transform(-43.94, -19.92)
print(round(x), round(y))
```

O resultado está na unidade do CRS de destino; não interprete os números como
longitude e latitude.

## No projeto

`src/test_municipios_indicadores.py` importa:

```python
from pyproj import Transformer
```

Os testes usam transformações para verificar os cálculos da geometria. Na
aplicação, as reprojeções são chamadas pela interface `to_crs` do GeoPandas.
