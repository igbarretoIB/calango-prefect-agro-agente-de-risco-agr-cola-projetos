# Bases climáticas e produtividade agrícola

Esta página descreve a origem, o processamento informado pelas fontes e a
construção da base utilizada pelo Calango Agro. Há duas escalas diferentes:
**climatologia municipal mensal** e **rendimento agrícola anual por UF e
cultura**. O painel combina essas referências com dados meteorológicos
recentes e previstos de uma API; eles não são a mesma base histórica.

## 1. Visão geral das fontes

| Fonte no projeto | Conteúdo | Escala e período | Uso no painel |
|---|---|---|---|
| `clima_municipios_brasileiros-main/clima_municipios_brasileiros-main/clima_historico_municipal.csv` | Climatologia derivada do TerraClimate, já agregada por município e mês. | Uma linha por município; médias mensais históricas de 1975–2024. | Referência climática estadual do mês. |
| `Produtividade_por estado/2023.xlsx`, `2024.xlsx`, `2025.xlsx` | IBGE, Produção Agrícola Municipal (PAM), tabela 1612 de lavouras temporárias. | Ano, UF e cultura; 2023, 2024 e 2025. | Rendimento anual estadual e média histórica de referência. |
| Open-Meteo, via API do projeto | Clima recente e previsão consultados a partir das coordenadas cadastradas. | Dias e município selecionado; sujeito à disponibilidade do serviço. | Condições atuais, histórico recente e previsão. |

As planilhas também apresentam Brasil e grandes regiões, mas **o importador
atual mantém apenas as 27 UFs**. Não são geradas tabelas separadas para Norte,
Nordeste, Centro-Oeste, Sudeste ou Sul, nem dados de rendimento por município.
“Produção” pode indicar quantidade colhida; o campo efetivamente importado é
**rendimento médio da produção**, não quantidade produzida.

## 2. Climatologia municipal: origem e geração

O CSV foi disponibilizado já processado pelo projeto **GeoBrasil Inteligente** <https://github.com/andr3nf/clima_municipios_brasileiros?utm_source=chatgpt.com>.
O `README.md` que acompanha esse arquivo descreve sua metodologia; o presente
repositório contém o CSV e esse documento, mas não contém o pipeline
geoespacial, os NetCDF originais ou os arquivos da malha usados na geração.
Assim, os passos abaixo reproduzem a **descrição da fonte**, não uma execução
do Calango nem um procedimento integralmente reproduzível com apenas este
repositório.

1. Obter as grades mensais anuais do
   [TerraClimate](https://www.climatologylab.org/terraclimate.html), em
   NetCDF, para o período e as variáveis adotadas pela fonte.
2. Preparar a malha municipal utilizada pelo projeto de origem em
   coordenadas geográficas `EPSG:4326` e recortar as grades globais para o
   Brasil.
3. Para cada variável, ano e mês, calcular a média espacial dos pixels
   disponíveis dentro do polígono municipal. Quando não há valor válido por
   esse método, a fonte informa que usa o pixel mais próximo do centroide.
4. Agrupar os valores anuais por mês do calendário e calcular uma média
   histórica para cada município. Por exemplo, `ppt_jan` resume os janeiros
   disponíveis no período, não um janeiro de um ano específico.
5. Derivar `temp_media` pela média entre temperatura mínima e máxima,
   `(tmin + tmax) / 2`, e organizar os resultados em uma linha por município,
   identificado pelo código IBGE.

O CSV local registra `1975` e `2024` como início e fim do período e identifica
`TerraClimate` como fonte em suas 5.570 linhas. Essa indicação do intervalo
não comprova, por si só, a presença individual de cada ano original. A
climatologia deriva de dados em grade e não é uma medição de estação no
município nem uma série diária ou anual de 2023 a 2025.

### Campos e unidades

| Grupo de campos no CSV | Significado | Unidade | Importado pelo Calango |
|---|---|---|---|
| `codigo_ibge`, `nome_municipio`, `uf` | Identificação do município. | Código, nome e sigla. | Sim. |
| `periodo_inicio`, `periodo_fim`, `fonte_clima` | Metadados da fonte. | Ano, ano e texto. | Sim. |
| `metodo_processamento` | Descrição do método espacial. | Texto. | Não; permanece no CSV de origem. |
| `temp_media_jan` até `temp_media_dez` | Temperatura média histórica de cada mês. | °C. | Sim. |
| `ppt_jan` até `ppt_dez` | Precipitação média histórica mensal. | mm/mês. | Sim. |
| `tmin_*`, `tmax_*`, `pet_*`, `aet_*`, `def_*` | Temperaturas mínima/máxima, evapotranspiração potencial/real e déficit hídrico. | °C ou mm/mês. | Não. |

O sufixo indica o mês, de `jan` a `dez`. O CSV é lido como UTF-8 com suporte
a BOM. A malha municipal obtida via `geobr` para o cadastro e o mapa é
**outra etapa**; ela não recria o CSV climático de origem.

## 3. IBGE: produção agrícola e rendimento

Os três arquivos locais identificam **IBGE — Produção Agrícola Municipal** e
**Tabela 1612**, relativa às lavouras temporárias. Os cabeçalhos apresentam
área plantada, área colhida, quantidade produzida, rendimento médio e valor
da produção. O importador lê apenas a coluna **Rendimento médio da produção**.

Para consultar ou preparar uma nova exportação:

1. Acesse o [SIDRA, tabela 1612](https://sidra.ibge.gov.br/tabela/1612), e
   confira a descrição da pesquisa PAM e as notas antes de usar os dados.
2. Selecione os anos de interesse, produtos de lavouras temporárias e a
   variável de rendimento médio, com cobertura de unidades da federação.
   As planilhas atuais também incluem Brasil e regiões; essas linhas não são
   utilizadas pelo importador.
3. Exporte em XLSX e confira título, ano, nomes das UFs, produto, coluna de
   rendimento, notas e unidades. Preserve o formato compatível descrito
   abaixo, com um arquivo por ano em `Produtividade_por estado/`.
4. Teste a importação em **base separada** antes de substituir dados da
   aplicação. A interface e o formato de exportação do SIDRA podem mudar.

Esses passos orientam uma nova extração; o projeto **não registra os cliques,
parâmetros completos, data de download ou URLs de exportação** que geraram os
três arquivos existentes. Não é possível garantir que uma nova exportação
reproduza exatamente os valores ou a disposição das abas originais.

### Formatos das planilhas locais

| Ano | Organização encontrada | Como `src/dataset.py` interpreta |
|---|---|---|
| 2023 | Uma aba por território; há também aba `Notas`. | Identifica a UF no segundo cabeçalho; cada linha é um produto. |
| 2024 | Uma aba por produto; há também aba `Notas`. | Identifica a cultura no terceiro cabeçalho; cada linha pode ser uma UF. |
| 2025 | Uma aba por território; há também aba `Notas`. | Usa o mesmo formato de 2023. |

O código usa `openpyxl` em modo de leitura e `data_only=True`, ignora a aba
`Notas` e a categoria `Total`, seleciona apenas nomes de UFs reconhecidos e
extrai a **quinta coluna** (`row[4]`) como rendimento. Valores sem cache de
fórmula podem chegar como ausentes. A mudança da posição das colunas ou dos
cabeçalhos exige revisão do importador; uma exportação de apenas uma variável
não necessariamente terá esse formato.

### Valores e unidades

- `None`, texto vazio, `..`, `...` e `X` são importados como `NULL`.
- `-` é interpretado pelo importador como `0.0`; zero permanece zero.
- Valores inválidos ou não finitos causam erro, em vez de virar zero.
- `Abacaxi*` usa **frutos/ha**; as demais culturas aceitas pelo importador
  usam **kg/ha**. Um novo nome com `*` não reconhecido interrompe a importação.
- A nota da fonte informa que o último ano divulgado pode ser preliminar e
  sujeito a revisão. Confirme a versão da publicação antes de atualizar.

Essas são regras da implementação e das notas das planilhas locais; consulte
a legenda da exportação nova antes de aplicar as mesmas interpretações.

## 4. Gerar a base SQLite do Calango

O importador é `src/dataset.py`; a tarefa `dataset` está definida em
`pyproject.toml`. Os comandos abaixo são para **PowerShell na raiz do projeto**.
É necessário Python 3.12, `uv` e os quatro arquivos de origem nos caminhos
citados. O programa não baixa nem reconstrói o CSV ou as planilhas.

### 4.1 Preparar o ambiente e as fontes

```powershell
uv sync
Test-Path 'clima_municipios_brasileiros-main\clima_municipios_brasileiros-main\clima_historico_municipal.csv'
Test-Path 'Produtividade_por estado\2023.xlsx'
Test-Path 'Produtividade_por estado\2024.xlsx'
Test-Path 'Produtividade_por estado\2025.xlsx'
```

Cada `Test-Path` deve retornar `True`. Não mova nem substitua os arquivos
originais sem preservar uma cópia e registrar a procedência.

### 4.2 Fazer uma importação isolada

```powershell
$db = 'data\calango-validacao.sqlite3'
if (Test-Path $db) { throw 'A base de validação já existe; escolha outro caminho.' }
uv run python -m src.dataset --db $db
```

Se a importação for bem-sucedida, o programa imprime o caminho e as
quantidades importadas. Se falhar, corrija a fonte ou o formato antes de
continuar; não use o arquivo de validação como se fosse uma importação válida.
O comando cria o diretório de destino se necessário.

### 4.3 Entender a transformação

1. Criar as tabelas analíticas se ainda não existirem e habilitar chaves
   estrangeiras na conexão.
2. Dentro de uma transação, apagar os dados anteriores de `clima_mensal`,
   `municipios_referencia` e `produtividade_estadual`.
3. Para cada linha do CSV, inserir a identificação e os metadados em
   `municipios_referencia` e transformar os 12 pares de temperatura/chuva
   em 12 linhas de `clima_mensal`.
4. Ler as três planilhas de acordo com o formato de cada ano, validar e
   inserir ano, UF, cultura, rendimento e unidade em `produtividade_estadual`.
   O programa exige pelo menos uma linha estadual para cada ano.
5. Concluir a transação. Se uma etapa falhar durante a substituição, a
   transação é revertida e os dados analíticos anteriores são preservados.
   A criação inicial do esquema ocorre antes dessa transação.

O cadastro `cadastro_municipios` é independente dessas três tabelas e não é
apagado pela reimportação. Preserve backups do SQLite e dos arquivos-fonte:
**reimportar substitui os dados analíticos existentes**. Não execute uma
reconstrução sobre uma base compartilhada sem autorização.

### 4.4 Conferir a base de validação

```powershell
$env:CALANGO_VALIDACAO_DB = (Resolve-Path $db).Path
@'
import os
import sqlite3
from pathlib import Path

path = Path(os.environ["CALANGO_VALIDACAO_DB"]).resolve()
with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
    print("Integridade:", db.execute("PRAGMA integrity_check").fetchone()[0])
    for table in ("municipios_referencia", "clima_mensal", "produtividade_estadual"):
        print(table, db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])
    for row in db.execute(
        "SELECT ano, COUNT(*), COUNT(DISTINCT uf) "
        "FROM produtividade_estadual GROUP BY ano ORDER BY ano"
    ):
        print("Ano, registros, UFs:", *row)
'@ | uv run python -
```

Compare as contagens e unidades com as fontes efetivamente usadas e investigue
diferenças. Na importação isolada executada em 14/12/2026, o resultado foi:

```text
Municipios: 5570; registros estaduais anuais: 3564.
Integridade: ok
municipios_referencia 5570
clima_mensal 66840
produtividade_estadual 3564
Ano, registros, UFs: 2023 1188 27
Ano, registros, UFs: 2024 1188 27
Ano, registros, UFs: 2025 1188 27
```

O caminho temporário impresso pelo importador foi omitido. Essas contagens
são uma fotografia, não metas fixas para futuras versões dos dados; contagem e
integridade também não garantem que os valores estejam corretos.

Para executar na base padrão da aplicação, somente após validar e proteger
eventuais dados existentes:

```powershell
uv run task dataset
```

O destino padrão é `data/calango.sqlite3`. O painel em Docker monta `data`
como volume; não é necessário colocar a base dentro da imagem.

## 5. Como o painel usa as referências

1. O usuário seleciona um município cadastrado e uma cultura disponível na
   UF. A API climática é consultada para as coordenadas cadastradas.
2. O último dia completo do histórico climático define o mês da comparação.
   `src.indicadores.referencia_estadual` calcula a média simples das
   temperaturas mensais dos municípios da UF que têm valor disponível.
3. Para chuva, calcula a média simples da precipitação mensal dos municípios
   com valor disponível e divide pelo número de dias do mês correspondente.
   Trata-se de uma **aproximação diária**, não de uma normal diária medida.
   As médias de temperatura e chuva podem usar quantidades diferentes de
   municípios. Não há ponderação por área ou produção.
4. `src.indicadores.produtividade` busca os rendimentos anuais da cultura e
   UF. `dashboard.servicos.montar_contexto` calcula a média simples apenas
   dos anos com rendimento positivo; zero e `NULL` não entram nessa média.
   A lista anual preserva os valores originais importados.
5. O painel, o agente e o PDF apresentam o contexto e suas limitações. Essa
   média estadual histórica **não é previsão de produtividade municipal**,
   nem estima causalidade entre chuva e rendimento.

Não é adequado combinar, sem metodologia adicional, médias de estados como se
fossem um rendimento de grande região, comparar culturas com unidades
diferentes ou tratar a referência climática como observação do dia. Consulte
[Componentes](componentes.md), [Código e docstrings](codigo.md) e
[Guia do usuário](guia_do_usuario.md) para detalhes de uso e implementação.

## 6. Referências e limitações de acesso

- Arquivo `README.md` incluído junto ao CSV climático: descrição do
  processamento espacial, unidades e limitações da fonte.
- [TerraClimate — informações do conjunto](https://www.climatologylab.org/terraclimate.html).
- [IBGE/SIDRA — tabela 1612](https://sidra.ibge.gov.br/tabela/1612) e notas
  incluídas nas planilhas locais.
- Em 14/12/2026, a tentativa automatizada de consulta às páginas externas do
  SIDRA e do IBGE retornou, respectivamente, HTTP 503 e HTTP 403. A
  identificação das planilhas nesta documentação foi conferida diretamente
  em seus títulos, notas e campos locais; a disponibilidade dos links pode
  variar.
