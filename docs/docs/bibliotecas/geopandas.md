# GeoPandas

## O que é e para que serve

GeoPandas estende estruturas tabulares com colunas de geometria e sistemas
de referência espacial. É uma dependência geográfica usada pelo geobr e
importada diretamente nos testes municipais.

## Funcionalidades

`GeoDataFrame` associa atributos a geometrias; `set_crs` ou o argumento `crs`
identificam o sistema, e `to_crs` reprojeta as coordenadas.
`geometry` retorna a coluna espacial; `loc` filtra linhas por condição.
`set_crs` atribui a referência conhecida sem mover coordenadas, enquanto
`to_crs` transforma os valores para outro sistema. Confundir essas operações
pode deslocar pontos ou produzir áreas incorretas.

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

Em `_geometria_municipal`, em `src/municipios.py`, o retorno do geobr é
filtrado, validado e reprojetado:

```python
geometria = geobr.read_municipality(code_muni=uf, year=2020, simplified=True)
cidade = geometria.loc[geometria["code_muni"].astype(int) == codigo]
if (
    len(cidade) != 1
    or cidade.geometry.is_empty.any()
    or cidade.geometry.isna().any()
):
    raise ValueError(f"Municipio {codigo} nao encontrado na malha geobr de 2020.")
return cidade.to_crs("EPSG:5880").geometry
```

Esse é o trecho real de `src/municipios.py`. `loc` seleciona a linha por código
IBGE, as condições rejeitam ausência, duplicidade e geometrias vazias ou nulas,
e `to_crs` transforma coordenadas antes de centroide ou ponto representativo.
Os testes também usam GeoPandas para montar uma malha controlada sem baixar
dados externos.

Exemplo de seleção e reprojeção de um município:

```python
cidade = dados.loc[dados["code_muni"] == 3106200]
geometria_projetada = cidade.to_crs("EPSG:5880")
print(geometria_projetada.geometry.area.iloc[0])
```

O exemplo pressupõe que `dados` já tenha CRS correto; a área resultante é
medida no sistema projetado. Escolha um CRS adequado à região e à operação.

## Operações principais e saída

| API | Para que serve |
|---|---|
| `GeoDataFrame(data, geometry=..., crs=...)` | Relaciona atributos e geometrias com CRS identificado. |
| `.loc[condição]` | Filtra feições pelos seus atributos. |
| `.geometry` | Acessa a coluna geométrica ativa. |
| `.set_crs(crs)` | Declara o CRS conhecido sem alterar coordenadas. |
| `.to_crs(crs)` | Transforma as coordenadas para outro CRS. |
| `.is_empty` / `.isna()` | Detecta geometria vazia ou nula. |

O exemplo didático imprime `EPSG:5880` (ou uma representação CRS
equivalente, conforme a versão). A área retornada pelo exemplo do projeto é
um valor numérico em unidade quadrada do CRS projetado; ela não deve ser
interpretada como metros quadrados quando o CRS não usar metros.

## Exemplo completo: filtrar e transformar

```python
import geopandas as gpd
from shapely.geometry import Point

locais = gpd.GeoDataFrame(
    {"nome": ["A", "B"]},
    geometry=[Point(-43.94, -19.92), Point(-46.63, -23.55)],
    crs="EPSG:4326",
)
selecionados = locais.loc[locais["nome"] == "A"]
projetados = selecionados.to_crs("EPSG:5880")
print(len(projetados), projetados.crs.to_string())
```

**Saída:**

```text
1 EPSG:5880
```

`GeoDataFrame` mantém atributos e geometria alinhados; `.loc` mantém a linha
que satisfaz a condição; `to_crs` transforma as coordenadas porque o CRS de
origem foi declarado corretamente. `set_crs` não faz essa transformação: use-o
somente quando estiver corrigindo/atribuindo metadados conhecidos.

## Agregação espacial, recorte e exportação

`GeoDataFrame.dissolve(by=...)` une geometrias por categoria e agrega colunas;
`clip(mask)` recorta feições pelo limite fornecido; `to_file(...)` exporta
para formatos geoespaciais compatíveis. Operações espaciais devem usar CRS
compatível e geometria válida. A operação `sjoin` combina atributos conforme
predicado espacial, por exemplo `within` ou `intersects`.

```python
import geopandas as gpd
from shapely.geometry import Polygon

gdf = gpd.GeoDataFrame(
    {"uf": ["MG", "MG"], "valor": [10, 20]},
    geometry=[
        Polygon([(0, 0), (1, 0), (1, 1), (0, 0)]),
        Polygon([(1, 0), (2, 0), (2, 1), (1, 0)]),
    ],
    crs="EPSG:4326",
)
por_uf = gdf.dissolve(by="uf", aggfunc={"valor": "sum"})
print(por_uf.loc["MG", "valor"], por_uf.geometry.iloc[0].geom_type)
```

```text
30 Polygon
```

O exemplo agrega dois polígonos pela coluna `uf` e soma `valor`. Para limites
reais, confira geometria inválida, CRS e a operação de agregação antes de
interpretar o resultado como área oficial.

### Junção espacial entre municípios e pontos

`gpd.sjoin(esquerda, direita, predicate="within")` localiza em qual polígono
cai cada ponto e preserva os atributos dos dois lados. Dependendo da
instalação, a operação requer um backend/índice espacial disponível.

```python
import geopandas as gpd
from shapely.geometry import Point, box

municipios = gpd.GeoDataFrame(
    {"municipio": ["A"]}, geometry=[box(-44, -20, -43, -19)], crs="EPSG:4326"
)
pontos = gpd.GeoDataFrame(
    {"estacao": ["P1"]},
    geometry=[Point(-43.5, -19.5)],
    crs="EPSG:4326",
)
resultado = gpd.sjoin(pontos, municipios, predicate="within")
print(resultado[["estacao", "municipio"]].values.tolist())
```

```text
[['P1', 'A']]
```

Para salvar uma camada depois de reprojetar, use
`camada.to_crs("EPSG:4326").to_file("camada.geojson", driver="GeoJSON")`.
GeoPandas não infere a projeção de coordenadas sem CRS declarado; não use
`set_crs` para simular uma reprojeção.

## Referência ampliada das principais APIs: referência prática por biblioteca

## GeoPandas: visão de API

Estende pandas com geometrias, CRS e operações geoespaciais.

`set_crs` declara CRS sem transformar; `to_crs` transforma coordenadas. Operações métricas devem usar projeção adequada. A junção espacial combina atributos por uma relação como `within` ou `intersects`.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `src/municipios.py` filtra feições por código IBGE, valida geometria e usa projeção para áreas.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `GeoDataFrame` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `GeoSeries` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_file` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_file` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_crs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `set_crs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `clip` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dissolve` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `sjoin` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `overlay` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `explore` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `geometry` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `crs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `is_valid` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `bounds` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import geopandas as gpd
from shapely.geometry import Point
gdf=gpd.GeoDataFrame({"cidade":["A"]}, geometry=[Point(-43.94,-19.92)], crs="EPSG:4326")
print(gdf.to_crs("EPSG:5880").geometry.iloc[0].geom_type)

```

Saída esperada:

```text
Point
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

print(version("geopandas"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
