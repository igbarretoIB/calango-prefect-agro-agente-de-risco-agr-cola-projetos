# pyproj

## O que é e para que serve

pyproj fornece transformações cartográficas usando a biblioteca PROJ.
No Calango, é importado nos testes geoespaciais para verificar coordenadas.

## Funcionalidades

`Transformer.from_crs` define a transformação entre sistemas de referência;
`always_xy=True` fixa a ordem longitude, latitude para coordenadas geográficas.
Uma transformação retorna coordenadas no CRS de destino; o nome do EPSG não
substitui a verificação de unidades, área de uso ou datum. Para conjuntos de
pontos, projete apenas depois de confirmar o CRS de origem.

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

Trecho do teste `test_centroide_usa_geometria_em_projecao_de_area`, em
`src/test_municipios_indicadores.py`:

```python
x, y = Transformer.from_crs(
    "EPSG:4326", "EPSG:5880", always_xy=True
).transform(-50, -20)
```

O teste cria coordenadas métricas para construir um polígono artificial em
EPSG:5880. Assim valida o cálculo do centroide sem baixar a malha municipal;
`always_xy=True` mantém longitude e latitude na ordem esperada para o CRS
geográfico. Na aplicação, as reprojeções são feitas por `GeoDataFrame.to_crs`.

`transform` aceita valores escalares ou sequências:

```python
xs, ys = conversor.transform([-43.94, -43.95], [-19.92, -19.93])
print(len(xs), len(ys))
```

A ordem dos vetores com `always_xy=True` é longitude e depois latitude; o
resultado do CRS projetado não deve ser passado diretamente como latitude e
longitude a uma API meteorológica.

## APIs principais e saída

| API | Para que serve |
|---|---|
| `Transformer.from_crs(origem, destino)` | Cria a transformação entre dois CRS. |
| `always_xy=True` | Mantém longitude/latitude como ordem de entrada para coordenadas geográficas. |
| `transform(x, y)` | Transforma um ou vários pontos e devolve coordenadas no CRS de destino. |
| `CRS.from_epsg(...)` | Permite inspecionar identificação, eixos e unidades de um CRS. |

O exemplo escalar imprime dois números arredondados no sistema projetado
EPSG:5880. O segundo imprime os comprimentos dos vetores transformados;
para duas entradas, a saída é `2 2`. Os valores projetados não são graus e
não podem ser passados como latitude/longitude.

## Transformação em lote e validação

```python
from pyproj import CRS, Transformer

origem = CRS.from_epsg(4326)
destino = CRS.from_epsg(5880)
transformador = Transformer.from_crs(origem, destino, always_xy=True)
xs, ys = transformador.transform([-43.94, -43.95], [-19.92, -19.93])
print(len(xs), len(ys), destino.axis_info[0].unit_name)
```

**Saída estrutural:** `2 2 metre` (a grafia da unidade pode variar por
versão de PROJ). A função aplica a mesma transformação a cada par de
coordenadas. Antes de calcular métricas, confirme o CRS de entrada, a ordem
dos eixos e se o CRS de destino cobre a região.

## Inspecionar CRS e distâncias geodésicas

`CRS.from_epsg(...)` cria uma representação de sistema de referência e
expõe `axis_info`, `area_of_use` e unidades. `Geod.inv(lon1, lat1, lon2,
lat2)` calcula azimutes e distância geodésica entre dois pontos, sem tratar a
Terra como plano. Use operações geodésicas para distâncias sobre a superfície;
use projeção adequada para operações planares locais.

```python
from pyproj import CRS, Geod

crs = CRS.from_epsg(4326)
azimute_inicial, azimute_final, distancia_m = Geod(ellps="WGS84").inv(
    -43.94, -19.92, -43.95, -19.93
)
print(crs.is_geographic, round(distancia_m) > 0)
```

```text
True True
```

O exemplo comprova que EPSG:4326 é geográfico e que a distância entre pontos
distintos é positiva; o valor exato depende das coordenadas e do elipsoide.
`Geod.inv` recebe longitude/latitude em graus e devolve distância em metros.

### Verificar unidade e domínio de uma transformação

```python
from pyproj import CRS, Transformer

origem = CRS.from_epsg(4326)
destino = CRS.from_epsg(5880)
transformador = Transformer.from_crs(origem, destino, always_xy=True)
x, y = transformador.transform(-43.94, -19.92)
print(origem.is_geographic, destino.axis_info[0].unit_name, round(x) != round(y))
```

O último valor é uma comparação numérica do exemplo, não um teste de
qualidade posicional. `Transformer` também oferece `transform_bounds` para
transformar limites e `description`/`accuracy` para inspecionar metadados da
operação. Confirme área de uso e ordem dos eixos antes de usar resultados em
mapas ou APIs que esperam coordenadas WGS84.

## Referência ampliada das principais APIs: referência prática por biblioteca

## pyproj: visão de API

Realiza conversão entre sistemas de referência e cálculos geodésicos.

`always_xy=True` fixa longitude/latitude na entrada. CRS geográfico usa graus; CRS projetado usa unidades métricas conforme sua definição. Distância geodésica usa `Geod.inv`, não `Polygon.length` em graus.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 Testes geoespaciais usam EPSG:5880 e `always_xy=True` para construir pontos em projeção métrica.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `CRS` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Transformer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Geod` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Proj` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `from_epsg` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `from_crs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `transform` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `transform_bounds` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `always_xy` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `is_geographic` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `axis_info` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `area_of_use` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `inv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from pyproj import CRS, Transformer
crs=CRS.from_epsg(5880)
transformer=Transformer.from_crs("EPSG:4326", crs, always_xy=True)
x,y=transformer.transform(-43.94,-19.92)
print(crs.is_projected, isinstance(x,float))

```

Saída esperada:

```text
True True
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

print(version("pyproj"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
