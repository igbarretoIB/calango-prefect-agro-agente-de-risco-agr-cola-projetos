# geobr

## O que é e para que serve

geobr disponibiliza dados geoespaciais brasileiros, como malhas municipais.
No projeto, fornece a geometria municipal simplificada de 2020 para cadastro,
centroide e contorno no mapa.

## Funcionalidades

`read_municipality` busca a malha de uma UF; o resultado geoespacial pode ser
filtrado por código IBGE e reprojetado com GeoPandas. A obtenção pode exigir
rede e o primeiro acesso pode demorar.

## Exemplo didático

```python
import geobr

municipios = geobr.read_municipality(code_muni="SP", year=2020, simplified=True)
print(municipios[["code_muni", "name_muni"]].head())
```

O exemplo consulta uma fonte externa e pode baixar arquivos. Não requer chave.

## No projeto

Trecho de `_geometria_municipal`, em `src/municipios.py`:

```python
geometria = geobr.read_municipality(code_muni=uf, year=2020, simplified=True)
cidade = geometria.loc[geometria["code_muni"].astype(int) == codigo]
```

A função verifica se existe exatamente uma geometria e a projeta antes de
calcular pontos. O cadastro usa ponto representativo; o mapa usa centroide.
A malha não cria a base histórica TerraClimate.
