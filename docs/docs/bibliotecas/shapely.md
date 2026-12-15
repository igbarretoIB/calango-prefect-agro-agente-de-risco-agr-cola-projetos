# Shapely

## O que é e para que serve

Shapely representa e manipula geometrias planas. O projeto valida polígonos e
multipolígonos do município e desenha seus anéis nos mapas.

## Funcionalidades

`Polygon`, `MultiPolygon`, propriedades como `is_empty` e operações sobre
geometrias ajudam a verificar e apresentar limites.

## Exemplo didático

```python
from shapely.geometry import Point, Polygon

limite = Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])
print(limite.contains(Point(1, 1)))  # True
```

As coordenadas são artificiais. Shapely trata coordenadas como plano; escolha
uma projeção apropriada antes de calcular áreas e distâncias.

## No projeto

Trecho de `limite_geobr`, em `src/municipios.py`:

```python
if not isinstance(geometria, (Polygon, MultiPolygon)) or geometria.is_empty:
    raise ValueError(f"Limite invalido na malha geobr do municipio {codigo}.")
```

O retorno ainda é uma malha simplificada e não serve como limite de propriedade.
