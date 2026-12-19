# geobr

## O que é e para que serve

geobr disponibiliza dados geoespaciais brasileiros, como malhas municipais.
No projeto, fornece a geometria municipal simplificada de 2020 para cadastro,
centroide e contorno no mapa.

## Funcionalidades

`read_municipality` busca a malha de uma UF; o resultado geoespacial pode ser
filtrado por código IBGE e reprojetado com GeoPandas. A obtenção pode exigir
rede e o primeiro acesso pode demorar.
Parâmetros importantes no projeto são a UF, o ano da malha e `simplified`.
Depois da leitura, a aplicação exige uma correspondência única pelo código
IBGE, usa a geometria para obter ponto representativo e centroide, e mantém
um cache em memória para evitar baixar a mesma malha repetidamente.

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

`read_municipality` carrega a malha da UF; `loc` escolhe a linha pelo código
IBGE, convertendo a coluna para inteiro para comparação consistente. A função
rejeita zero ou múltiplas correspondências e geometrias ausentes, depois
reprojeta para EPSG:5880 antes dos cálculos espaciais. O cadastro usa um ponto
representativo; o mapa usa o centroide. A malha não cria a base histórica
TerraClimate.

Ao testar o retorno em uma execução local autorizada, inspecione CRS e
quantidade de polígonos antes de selecionar:

```python
municipios = geobr.read_municipality(code_muni="SP", year=2020, simplified=True)
print(municipios.crs, len(municipios))
```

Esse acesso pode baixar dados do provedor. CRS ausente ou geometrias
duplicadas devem ser tratadas explicitamente, não interpretadas como
coordenadas WGS84.

## APIs principais e saída

| Parâmetro/API | Efeito |
|---|---|
| `read_municipality(code_muni=...)` | Lê a malha da UF ou do município indicada. |
| `year=2020` | Escolhe a edição da malha municipal utilizada pelo projeto. |
| `simplified=True` | Solicita geometria simplificada para reduzir o custo de renderização. |
| Colunas `code_muni`, `name_muni`, `geometry` | Identificam município e geometria retornada. |

O exemplo didático imprime as colunas `code_muni` e `name_muni` das primeiras
linhas. O número de linhas e os nomes dependem da malha baixada; no projeto,
uma seleção bem-sucedida precisa encontrar exatamente um `code_muni` antes
de prosseguir ao cálculo de coordenadas.

## Seleção por código IBGE

Uma leitura retorna a malha do recorte solicitado, não apenas uma cidade. O
fluxo de uso no projeto é:

```python
malha = geobr.read_municipality(
    code_muni="MG",
    year=2020,
    simplified=True,
)
cidade = malha.loc[malha["code_muni"].astype(int) == 3106200]
if len(cidade) != 1:
    raise ValueError("O código IBGE não identificou exatamente um município.")
```

`code_muni` aceita o recorte de UF ou município conforme a função e a versão
da biblioteca; o projeto consulta a UF e filtra pelo código IBGE municipal.
O resultado esperado é uma única linha geográfica. CRS e geometria precisam
ser conferidos antes de usar coordenadas ou fazer transformações.

## Outras funções de leitura da malha

Além de `read_municipality`, geobr disponibiliza funções como `read_state` e
`read_country`, que carregam recortes espaciais em níveis diferentes. Os
resultados são `GeoDataFrame`s; consulte `columns`, `crs` e a documentação da
versão instalada antes de depender de uma coluna ou edição específica.

```python
import geobr

estados = geobr.read_state(year=2020, simplified=True)
print(estados.crs is not None, len(estados), "geometry" in estados.columns)
```

**Saída estrutural:** três valores: se o CRS está definido, quantidade de
estados na edição consultada e se a coluna de geometria está presente. O
número e os metadados dependem da malha escolhida. Funções `read_*` podem
baixar dados em sua primeira execução; depois valide os códigos IBGE antes de
combinar com dados do painel.

### Fluxo de uso: baixar, selecionar e exportar

`code_muni` pode recortar por UF; o DataFrame resultante ainda precisa ser
filtrado pelo código IBGE da cidade. O fluxo abaixo exporta apenas após
verificar que a seleção é única:

```python
malha = geobr.read_municipality(
    code_muni="MG", year=2020, simplified=True
)
selecionada = malha.loc[malha["code_muni"].astype(int) == 3106200]
if len(selecionada) != 1:
    raise ValueError("Esperava exatamente uma feição municipal.")
selecionada.to_file("municipio.geojson", driver="GeoJSON")
```

Esse exemplo faz acesso à fonte de dados e grava `municipio.geojson` no
diretório atual. `simplified=True` reduz vértices para visualização, não é uma
malha adequada para delimitação cadastral de alta precisão. Antes de exportar,
confira se o consumidor espera coordenadas em EPSG:4326; GeoJSON usa longitude
e latitude em WGS84.

## Referência ampliada das principais APIs: referência prática por biblioteca

## geobr: visão de API

Disponibiliza malhas oficiais brasileiras como GeoDataFrames.

Funções `read_*` podem baixar dados geoespaciais na primeira execução. O projeto usa 2020 simplificada, filtra pelo código IBGE municipal e valida uma única feição.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `src/municipios.py` usa `read_municipality`, compara `code_muni` e reprojeta para EPSG:5880.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `read_municipality` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_state` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_region` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_country` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_meso_region` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_micro_region` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_amazon` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `year` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `simplified` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_crs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_file` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import geobr
states = geobr.read_state(year=2020, simplified=True)
print(states.crs is not None, "geometry" in states.columns)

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

print(version("geobr"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
