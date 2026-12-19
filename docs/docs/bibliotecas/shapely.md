# Shapely

## O que é e para que serve

Shapely representa e manipula geometrias planas. O projeto valida polígonos e
multipolígonos do município e desenha seus anéis nos mapas.

## Funcionalidades

`Polygon`, `MultiPolygon`, propriedades como `is_empty` e operações sobre
geometrias ajudam a verificar e apresentar limites.
`is_valid` verifica consistência topológica; `bounds` fornece os extremos
`(minx, miny, maxx, maxy)`, e `exterior.coords` permite percorrer o contorno de
um polígono. Para multipolígonos, cada parte deve ser tratada individualmente.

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
geometria = _geometria_municipal(codigo, uf).to_crs("EPSG:4326").iloc[0]
if not isinstance(geometria, (Polygon, MultiPolygon)) or geometria.is_empty:
    raise ValueError(f"Limite invalido na malha geobr do municipio {codigo}.")
return geometria
```

O método transforma a geometria para WGS84 e seleciona o único registro; em
seguida verifica se o tipo é polígono/multipolígono e se não está vazio. Esse
limite simplificado serve à visualização do mapa, não à demarcação de
propriedade.

Exemplo de leitura dos limites e teste de inclusão:

```python
minx, miny, maxx, maxy = limite.bounds
print(limite.is_valid, round(minx, 3), round(maxx, 3))
```

`bounds` usa as mesmas unidades e CRS da geometria. A simplificação municipal
serve à visualização, não à demarcação de terreno nem a cálculos oficiais de
área.

## Operações principais e saída

| API | Para que serve |
|---|---|
| `Point(x, y)` | Representa um ponto em coordenadas planas. |
| `Polygon(coords)` / `MultiPolygon(parts)` | Representa um limite com um ou vários polígonos. |
| `.contains(geometry)` | Testa inclusão topológica estrita. |
| `.is_empty` / `.is_valid` | Verifica geometria vazia ou validade topológica. |
| `.bounds` | Retorna `(minx, miny, maxx, maxy)`. |
| `.representative_point()` / `.centroid` | Calcula ponto interno ou centro geométrico. |
| `.__geo_interface__` | Expõe uma representação interoperável do objeto geográfico. |

O teste do quadrado imprime `True`. O limite cadastrado no projeto é
transformado para WGS84 para renderização; áreas e distâncias devem ser
calculadas em projeção adequada, não diretamente em graus.

Exemplo isolado de área e centroide, com coordenadas planas:

```python
quadrado = Polygon([(0, 0), (2, 0), (2, 2), (0, 2)])
ponto = quadrado.representative_point()
print(quadrado.area, quadrado.centroid.x, quadrado.centroid.y, quadrado.contains(ponto))
```

```text
4.0 1.0 1.0 True
```

## Operações geométricas e relações espaciais

`intersection`, `union` e `difference` constroem geometrias resultantes;
`intersects`, `within` e `contains` retornam relações booleanas; `buffer`
cria uma região ao redor da geometria em unidades do plano. `area`, `length`
e `distance` também usam unidades das coordenadas: graus de longitude e
latitude não são metros.

```python
from shapely.geometry import box

a = box(0, 0, 2, 2)
b = box(1, 1, 3, 3)
intersecao = a.intersection(b)
print(intersecao.area, a.intersects(b), a.union(b).area)
```

```text
1.0 True 7.0
```

Os quadrados sobrepõem uma unidade quadrada; sua união cobre sete unidades
quadradas. São coordenadas artificiais em plano, adequadas para demonstrar
topologia, não para estimar áreas agrícolas em graus.

### Reparar e serializar geometrias

`shapely.is_valid` testa validade e `shapely.make_valid` tenta produzir uma
geometria válida a partir de uma inválida. A saída pode mudar de tipo, por
exemplo, de `Polygon` para `MultiPolygon` ou `GeometryCollection`; examine o
resultado antes de exportar. `shapely.to_geojson` serializa para GeoJSON em
versões compatíveis.

```python
import shapely
from shapely.geometry import Polygon

poligono = Polygon([(0, 0), (2, 2), (0, 2), (2, 0), (0, 0)])
corrigido = shapely.make_valid(poligono)
print(shapely.is_valid(poligono), shapely.is_valid(corrigido), corrigido.geom_type)
```

**Saída esperada:** `False True` e um tipo geométrico válido. O tipo final
depende do formato da geometria reparada; não force conversão para Polygon
sem verificar. Reprojeção não é função do Shapely: use GeoPandas ou pyproj
para transformar o CRS antes das operações métricas.

### Coordenadas, bounds e GeoJSON

`geom.coords` expõe coordenadas de pontos/linhas; polígonos usam
`geom.exterior.coords` e `geom.interiors`. `geom.bounds` dá o retângulo
envolvente, e `geom.__geo_interface__` permite interoperar com bibliotecas
como Folium. Para geometria vazia, valide `is_empty`; para valores nulos,
valide-os antes de chamar métodos Shapely.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Shapely: visão de API

Representa pontos, linhas e polígonos e aplica relações/topologia.

Operações usam o CRS da geometria. Em graus, `area` e `length` não são hectares/metros. Geometria inválida pode exigir `make_valid`; o resultado precisa ser conferido.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `src/municipios.py` valida `Polygon`/`MultiPolygon`, geometria vazia e representatividade.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Point` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `LineString` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Polygon` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `MultiPolygon` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `box` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `buffer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `intersection` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `union` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `difference` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `contains` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `within` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `intersects` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `centroid` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `representative_point` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `is_valid` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `make_valid` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `bounds` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from shapely.geometry import box
a,b=box(0,0,2,2),box(1,1,3,3)
print(a.intersection(b).area,a.union(b).area,a.intersects(b))

```

Saída esperada:

```text
1.0 7.0 True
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

print(version("shapely"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
