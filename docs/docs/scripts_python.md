# Scripts Python: funções, entradas e saídas

Esta referência descreve os módulos Python usados pela aplicação, pipeline e
ferramentas do projeto. Os caminhos são relativos à raiz do repositório.
As assinaturas completas, docstrings e trechos de código disponíveis estão em
[Código e docstrings](codigo.md); a descrição das bases está em
[Bases climáticas e IBGE](bases_de_dados.md).

Nas tabelas, **None** significa que a função não retorna um valor útil; ela
pode ainda gravar arquivos, atualizar o banco ou executar outro serviço.
`Path` representa um caminho, `dict` um dicionário e `list` uma lista. Valores
opcionais podem ser `None`. Exceções interrompem a operação, salvo onde a
interface informa o erro ao usuário.

!!! warning "Segurança e interpretação"
    Consultas meteorológicas e ao agente dependem de serviços externos.
    Cadastro, importação, deployment e geração de arquivos alteram o ambiente:
    use cópias de teste ou um ambiente autorizado. Não registre credenciais.
    Rendimento estadual é referência histórica, não previsão municipal; os
    seguros e valores de indenização são simulações, não pagamentos.

## Base analítica e cadastro

### `src/dataset.py` — importação das fontes

Lê o CSV climático e as planilhas anuais do IBGE; cria ou atualiza as tabelas
analíticas no SQLite. O comando `uv run task dataset` executa `main`; para
selecionar outro banco, use `uv run python -m src.dataset --db CAMINHO`.
A reimportação substitui os dados analíticos, preservando a tabela de cadastro
independente; use um destino de teste se não quiser alterar a base atual.

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `create_schema` | Conexão SQLite. | `None`; cria tabelas analíticas se necessário. |
| `optional_number` | Valor numérico ou símbolo da fonte. | `float` ou `None`; rejeita valor inválido/não finito. |
| `yield_unit` | Nome da cultura na planilha. | Unidade: `kg/ha` ou, para `Abacaxi*`, `frutos/ha`. |
| `import_climate` | Conexão e caminho do CSV. | Quantidade de municípios; insere municípios e meses. |
| `productivity_rows` | Caminho XLSX e ano. | Iterador de `(ano, UF, cultura, rendimento, unidade)`. |
| `rebuild_database` | Caminho do SQLite, CSV climático e diretório das planilhas. | `(número de municípios, número de registros estaduais)`; substitui os dados importados em transação. |
| `main` | Argumento opcional `--db`. | `None`; executa a importação e imprime os totais. |

Exemplo de tratamento dos símbolos da fonte, sem acessar arquivos:

```python
from src.dataset import optional_number

print(optional_number("..."))  # None: valor indisponível
print(optional_number("-"))    # 0.0: zero indicado pela fonte
```

### `src/municipios.py` — catálogo, cadastro e geometria

`Municipio` é um registro com código IBGE, nome, UF, latitude e longitude.
As funções geográficas usam a malha simplificada de 2020 do geobr, podendo
necessitar de acesso à fonte. Coordenadas são retornadas como
`(latitude, longitude)` em WGS84.

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `abrir_base` | Caminho do SQLite existente. | Conexão SQLite; falha se a base não existir. |
| `preparar_cadastro` | Caminho do banco. | `None`; cria tabela de cadastro se necessário. |
| `catalogo` | UF e banco. | Lista de pares `(código IBGE, nome)`. |
| `importar_municipios_carteira` | Banco e CSV da carteira. | Quantidade inserida; preserva cadastros existentes e rejeita dados ambíguos. |
| `garantir_municipio_padrao` | Banco. | `None`; cadastra Luiziânia/SP se necessário. |
| `coordenadas_geobr` | Código IBGE e UF. | Ponto representativo dentro da geometria municipal. |
| `centroide_geobr` | Código IBGE e UF. | Centroide calculado em projeção de área; pode ficar fora do município. |
| `limite_geobr` | Código IBGE e UF. | `Polygon` ou `MultiPolygon` simplificado. |
| `cadastrar` | Código, latitude, longitude e banco. | `None`; valida e insere ou atualiza o cadastro. |
| `cadastrados` | Banco. | Lista de objetos `Municipio` cadastrados. |

### `src/indicadores.py` — referências estaduais

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `culturas` | UF e banco. | Nomes de culturas com rendimento positivo em algum dos anos importados. |
| `produtividade` | UF, cultura e banco. | Lista de registros com `ano`, `rendimento` e `unidade`; preserva ausências. |
| `referencia_estadual` | UF, data e banco. | Médias mensais e contagem de municípios; inclui chuva mensal dividida pelos dias do mês como aproximação diária. |

### `src/carteira.py` — seguros simulados

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `preparar_esquema` | Banco existente. | `None`; cria as tabelas de cadastro e seguros, sem migrar o CSV original. |
| `preparar_carteira` | Banco e CSV original. | `None`; migra uma vez, preserva o original e exporta `carteira.csv` na pasta do banco. |
| `registrar_seguro` | Código IBGE, UF, cultura, coordenadas e banco. | `None`; cadastra ou atualiza cidade e cria seguro para nova combinação cidade/cultura, sincronizando o CSV exportado. |
| `seguros` | Banco e código municipal. | Lista de dicionários com cultura, limites climáticos e valor segurado. |

Na migração e no cadastro, limites são simulados; nova combinação recebe
temperatura máxima inteira entre 30 e 45 °C, precipitação mínima inteira entre
5 e 10 mm e, no cadastro, valor segurado entre R$ 2.000 e R$ 5.000. Uma
combinação existente não recebe nova apólice. Se a exportação falhar, o banco
pode já ter sido gravado; a mensagem orienta tentar novamente.

### `src/risco.py` — regras compartilhadas

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `classificar_temperatura` | Temperatura em °C e limite máximo. | `Normal`, `Alerta` ou `Crítico`; exige limite acima de 27 °C e números finitos. |
| `classificar_precipitacao` | Chuva em mm e limite mínimo. | `Normal`, `Alerta` ou `Crítico`; exige chuva não negativa e limite entre 0 e 15 mm. |
| `combinar_riscos` | Classificações de temperatura e chuva. | `(pior status, fator)` com fator 0, 0,1 ou 0,2. |
| `avaliar_risco` | Temperatura, chuva, limite máximo e limite mínimo. | `(status temperatura, status chuva, pior status, fator)`. |

Exemplo local, sem rede e sem alteração de arquivos:

```python
from src.risco import avaliar_risco

resultado = avaliar_risco(
    temperatura=30, precipitacao=6, limite_maximo=35, limite_minimo=7
)
print(resultado)
# ('Alerta', 'Crítico', 'Crítico', 0.2)
```

## Painel Dash e agente

### `dashboard/servicos.py` — obter e combinar dados

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `consultar_clima` | `Municipio` e URL base da API interna. | `dict` meteorológico; faz requisição HTTP e propaga falhas. |
| `montar_contexto` | Município, cultura, resposta climática e banco. | `dict` com último dia completo, referências estaduais, rendimentos e metodologia. |
| `desvio` | Valor, referência e unidade. | Texto acima/abaixo/na média ou mensagem de dados insuficientes. |

### `dashboard/app.py` — interface e callbacks

O módulo monta o layout Dash. `main()` carrega a configuração, prepara
municípios e carteira e inicia o servidor; `uv run task dashboard` usa a base
e a configuração locais. A API climática deve estar disponível.

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `icone` | Nome e tamanho do ícone. | Componente `html.Span` decorativo. |
| `texto_numero` | Número opcional e unidade. | Texto formatado ou indicação de ausência. |
| `selecao_cadastrada` | Banco, código, cultura e UF opcional. | Par `(Municipio ou None, apólice ou None)`. |
| `painel_risco` | Dados climáticos e apólice opcional. | Seção Dash com riscos simulados atuais e diários. |
| `condicao_climatica` | Código meteorológico WMO e indicador noturno. | Par de ícone textual e descrição. |
| `previsao_semana` | Dicionário climático. | Seção Dash com condições atuais e previsões. |
| `grafico_mapa` | Coordenadas, nome, descrição, zoom e limite opcional. | Figura Plotly do município. |
| `mapa_nasa_html` | Coordenadas, nome e limite. | HTML do mapa Folium com mosaico histórico NASA. |
| `grafico_clima` / `grafico_vento` | Dicionário climático. | Figura Plotly de temperatura/chuva ou vento, respectivamente. |
| `grafico_produtividade` | Lista de rendimentos anuais. | Figura Plotly do rendimento estadual. |
| `visualizacoes` | Município, clima e rendimentos, possivelmente ausentes. | `html.Div` com mapa e gráficos ou estados de indisponibilidade. |
| `renderizar_conversa` | Lista de mensagens. | Lista de componentes de conversa. |
| `criar_app` | Caminho do banco e URL opcional da API. | Instância `Dash`, com layout e callbacks registrados. |
| `main` | Configuração do ambiente. | `None`; prepara dados e inicia o servidor Dash. |

Os callbacks abaixo são funções internas de `criar_app`, chamados pelo Dash,
não uma API independente. Os nomes de entradas representam os controles e
estados da interface.

| Callback | Entradas | Saídas e efeitos |
|---|---|---|
| `opcoes_catalogo` / `opcoes_cultura_cadastro` | UF de cadastro. | Opções de municípios ou culturas. |
| `registrar` | Clique, UF, código, cultura e versão. | Mensagem e versão atualizada; executa cadastro e seguro. |
| `opcoes_uf` | Versão e UF selecionada. | UFs cadastradas e seleção válida. |
| `opcoes_cidades` | UF, versão e município selecionado. | Opções cadastradas e código selecionado. |
| `opcoes_culturas` | UF e cultura selecionada. | Opções estaduais e cultura selecionada. |
| `disponibilidade` | Seleção, contexto, token e estado de processamento. | Habilitação do PDF/chat, opções de modo e mensagens. |
| `atualizar` | Município, cultura, clique e versão. | Conteúdo do painel, contexto climático e token do relatório. |
| `selecionar_mapa` | Tipo de mapa, município e cliques. | Figura/iframe, visibilidade e avisos sobre a fonte. |
| `baixar_relatorio` | Clique, token e seleção. | Download PDF e mensagem, ou erro sem download; valida cadastro e recorte. |
| `perguntar` | Clique, seleção, modo, pergunta, contexto e histórico. | Histórico, componentes de conversa, mensagem e campo; pode consultar API e agente. |

### `dashboard/fluxo_cadastro.py` — fluxo de cadastro

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `registrar_cidade` | Código IBGE, UF, cultura e caminho do banco como texto. | `None`; task Prefect que reaproveita coordenadas ou consulta geobr e registra o seguro. |
| `fluxo_cadastro` | Os mesmos argumentos. | `None`; flow que chama a task. |
| `executar_cadastro` | Código, UF, cultura e banco como `Path`. | `None`; exige `PREFECT_API_URL` e executa o flow. |

### `agente/chat.py` e `agente/seguro.py` — respostas

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `chat.responder` | Pergunta, contexto público, histórico opcional e origem `chat` ou `relatorio`. | Texto do agente; envia pergunta e contexto à Groq, com LangSmith opcional. Valida chave e histórico. |
| `seguro.responder_seguro` | Cidade, cultura, clima, apólice simulada e conversa opcional. | Texto Markdown calculado localmente; LangSmith opcional recebe pergunta, histórico e resposta com valores simulados. |

O histórico do agente aceita até 20 mensagens alternadas de usuário e
assistente. Na ausência de combinação cadastrada, a interface informa que
não há dados; não chama a função de seguro com uma apólice inexistente.
Veja [Seguro simulado](seguros_simulados.md) e
[Componentes](componentes.md#conversa-com-o-agente).

### `agente/rastreamento.py` — destino e traces locais

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `configurar_destino` | Variáveis de tracing, chave, agente, ambiente e projeto. | `(ativo, projeto, endereço)`; valida opções e constrói o endereço de agente quando habilitado. |
| `rastrear_operacao` | Origem `seguro` ou `pdf` e entradas explicitamente fornecidas. | Context manager de `RunTree`, ou `None` se desativado; envia execução, resultado e falha genérica ao LangSmith. |

O trace do seguro recebe pergunta e histórico como entradas e a resposta como
saída. O trace do PDF é somente operacional: não inclui snapshot, análise,
gráficos ou bytes do documento. A configuração inválida falha explicitamente;
com tracing desligado, a operação continua sem criar cliente LangSmith.
Consulte [destinos e conteúdo dos traces](bibliotecas/langsmith.md#traces-dos-tres-caminhos).

### `dashboard/fluxo_relatorio.py` — orquestração do relatório

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `recuperar_dados` | Identificador temporário. | `(snapshot, lista de figuras)` da memória do processo. |
| `redigir_analise` | Contexto público selecionado. | Texto do agente; pode consultar Groq. |
| `gerar_documento` | Snapshot, análise e figuras Plotly. | PDF em `bytes`. |
| `fluxo_relatorio` | Identificador temporário. | `bytes` do PDF, encadeando as três tasks. |
| `executar_fluxo` | Snapshot e figuras. | `bytes` do PDF; exige Prefect configurado e remove dados temporários mesmo em falha. |

### `dashboard/relatorio.py` — HTML e PDF do painel

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `montar_html` | Snapshot do painel, análise Markdown e figuras Plotly. | HTML com dados, alertas, gráficos e análise; restringe recursos inseguros no Markdown. |
| `gerar_pdf` | Os mesmos dados. | PDF em `bytes`; renderiza o HTML e imprime com Chromium/Playwright. |

## API meteorológica e pipeline Prefect

### `prefect/prefect-workers/api/app.py` — FastAPI

`DailyRain` modela uma data e sua precipitação, com temperatura, vento e
código WMO opcionais. `WeatherSummary` reúne condições atuais, acumulados e
listas diárias. A API expõe sua documentação interativa em `/docs`.

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `health` | Nenhuma; `GET /health`. | `{"status": "ok"}`. |
| `get_weather` | Latitude de -90 a 90, longitude de -180 a 180 e data ISO opcional; `GET /v1/weather`. | `WeatherSummary` com temperatura atual, histórico e previsão; consulta Open-Meteo e retorna erro HTTP quando a resposta é inválida ou indisponível. |

A referência ancora as janelas diárias; a temperatura `current` continua
sendo a temperatura atual fornecida pela API, não uma observação histórica
da data solicitada. A resposta mantém acumulado de 30 dias para uso da API e
do pipeline, mesmo que essa coluna não seja exibida no painel.

### `prefect/prefect-workers/flows/logic.py` — regras do pipeline

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `municipality_key` | Nome de município. | Texto normalizado em caixa baixa e espaços reduzidos. |
| `load_policies` | Caminho de CSV. | Lista de apólices validadas; usada como alternativa para leitura de arquivo. |
| `load_policies_database` | Caminho do banco SQLite de seguros. | Lista de apólices validadas; abre o banco em somente leitura. |
| `unique_municipalities` | Lista de apólices. | Lista de municípios e coordenadas sem duplicatas; rejeita coordenadas conflitantes. |
| `failure_rate_exceeded` | Falhas, total e limite opcional (padrão 0,20). | `True` somente se a proporção for maior que o limite. |
| `temperature_is_suspicious` | Temperaturas Open-Meteo e OpenWeatherMap em °C. | `True` se a diferença absoluta for superior a 3 °C. |
| `decide_policies` | Apólices e coleta. | `dict` com listas `indemnities`, `alerts` e `manual_checks`; não realiza pagamentos. |

### `prefect/prefect-workers/flows/clima.py` — coleta e processamento

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `capturar_municipio` | Dicionário com nome/coordenadas e data ISO. | Task que consulta as duas fontes e retorna temperaturas, chuva, séries e indicador de suspeita; usa Secret Block. |
| `salvar_coleta` | Dicionário da coleta. | Caminho do snapshot como texto; grava a coleta. |
| `coletar_dados_climaticos` | Data ou timestamp ISO opcional. | Dicionário da coleta com resultados, falhas e apólices; consulta municípios em paralelo e grava snapshot. |
| `calcular_decisoes` | Dicionário de coleta. | Decisões e metadados; grava snapshot e registra logs. |
| `processar_indenizacoes` | Data ou timestamp ISO opcional. | Decisões calculadas a partir do snapshot mais recente da data. |

A coleta falha quando **mais de** 20% dos municípios falham, após persistir
o resultado parcial. O processamento verifica esse mesmo limite; as
classificações e indenizações são simuladas.

### `prefect/prefect-workers/flows/storage.py` — snapshots

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `data_root` | Variável opcional `CLIMATE_DATA_DIR`. | Caminho absoluto da raiz de dados. |
| `save_snapshot` | Categoria, data de referência e dicionário serializável. | `Path` do JSON versionado; também atualiza `latest.json`. |
| `load_latest_snapshot` | Categoria e data de referência. | Dicionário do JSON mais recente; falha se ausente ou inválido. |

### `prefect/prefect-workers/deploy.py` — registro no Prefect

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `register_indemnity_automation` | UUID dos deployments de coleta e processamento. | `None`; cria ou atualiza a Automation. O gatilho corresponde ao evento `Completed` relacionado ao flow de coleta e a ação usa o UUID do deployment de processamento. |
| Bloco principal | Configuração Prefect e work pool `encontro-05`. | Registra os dois deployments, agenda a coleta e cria/atualiza a Automation. |

O registro pode alterar deployments e automações existentes e ativar
execuções programadas. Consulte o [guia do usuário](guia_do_usuario.md#5-registrar-os-deployments).

## Utilitários, documentação e testes

### `scripts/coverage_report.py` — testes e cobertura

`main()` lê `--headless`, executa pytest com `pytest-cov` e gera
`htmlcov/index.html`. Em sucesso, abre o relatório no Chromium pelo
Playwright; sem `--headless`, aguarda o fechamento da janela. Retorna o código
de falha do pytest ou zero em sucesso e sinaliza arquivo ausente.

```powershell
uv run task coverage
uv run task coverage-headless
```

### Scripts de diagnóstico LangSmith

`scripts/test_agent.py` e `scripts/test_langsmith_connection.py` carregam o
`.env` com precedência sobre o processo. Com `--diagnostico`, exibem somente
configuração local e detectam conflitos; não criam cliente nem acessam a rede.
Sem essa opção, o primeiro envia trace ao agente e o segundo lista projetos e
envia trace ao projeto. A saída da função e `flush()` não comprovam que o
trace foi persistido. A importação desses módulos pelo pytest não os executa.
Veja [variáveis e comandos](bibliotecas/langsmith.md#variaveis-e-diagnostico-de-destino).

### `docs/serve_docs.py` — servidor local da documentação

| Função | Entradas | Saída e efeitos |
|---|---|---|
| `aguardar_servidor` | URL e timeout em segundos. | `None` quando o servidor responde; falha ao exceder o tempo. |
| `abrir_com_playwright` | URL e indicador `headless`. | `None`; abre a documentação em Chromium. |
| `main` | Argumentos `--host`, `--port` e `--headless`. | Código inteiro; inicia MkDocs, abre o navegador e gerencia processo e configuração temporária. |

No Compose a documentação usa o comando MkDocs da imagem; o script acima é
uma alternativa local. Consulte [MkDocs](bibliotecas/mkdocs.md).

### Funções auxiliares internas

As funções iniciadas por `_` são detalhes internos dos módulos, não pontos de
entrada estáveis para outras aplicações. Elas aparecem aqui para facilitar a
leitura do código.

| Módulo e função | Entradas | Saída e efeitos |
|---|---|---|
| `municipios._nome_normalizado` | Nome. | Texto normalizado para comparação. |
| `municipios._geometria_municipal` | Código e UF. | Geometria municipal projetada, obtida do geobr e mantida em cache. |
| `carteira._criar_tabela` | Conexão SQLite. | `None`; cria tabelas de seguro e migração. |
| `carteira._exportar` | Conexão e destino. | `None`; exporta o CSV por substituição de arquivo temporário. |
| `carteira._sincronizar_csv` | Caminho do banco. | `None`; sincroniza o CSV na pasta do banco ou sinaliza falha. |
| `app._grafico_vazio` | Título e mensagem. | Figura Plotly usada quando faltam dados. |
| `chat._configurar_rastreamento` | Variáveis de ambiente do LangSmith. | Par `(ativo, projeto)`; valida a configuração. |
| `relatorio._analise_html` | Análise Markdown. | HTML processado com restrições de segurança. |
| `relatorio._valor` | Número opcional e unidade. | Texto formatado para o relatório. |
| `relatorio._tabela` | Cabeçalhos e linhas. | HTML de tabela. |
| `api.app._finite_number` | Valor recebido e nome do campo. | `float` finito ou erro HTTP. |
| `api.app._weather_code` | Código meteorológico opcional. | Inteiro válido ou `None`; rejeita código inválido. |
| `clima._reference_date` | Data/timestamp ISO ou `None`. | Data ISO no fuso de São Paulo. |
| `clima._finite_temperature` | Valor e nome da fonte. | Temperatura finita como `float` ou erro. |
| `clima._fetch_openweather_temperature` | Coordenadas e chave. | Temperatura atual em °C; faz requisição externa sem incluir a chave nas mensagens de erro. |
| `storage._write_json_atomically` | Destino e dicionário. | `None`; escreve JSON por substituição de arquivo temporário. |

O agente também define internamente a ferramenta
`consultar_dados_selecionados`: ela não recebe argumentos e devolve o contexto
selecionado serializado em JSON para o modelo.

### `pdf/generate_report_pdf.py` — PDF de Markdown

Este utilitário produz um PDF de documentação usando Microsoft Edge; é
separado do PDF agroclimático do painel. Requer as dependências do ambiente
e um executável Edge disponível.

| Função ou tipo | Entradas | Saída e efeitos |
|---|---|---|
| `Heading` | Dados de título. | Registro usado para montar o sumário. |
| `find_edge` | Caminho opcional do executável. | `Path` do Edge encontrado. |
| `build_cover` | Título, autor e data. | HTML da capa. |
| `render_mermaid_flowchart` | Código Mermaid e identificador. | SVG do subconjunto `flowchart LR` suportado. |
| `render_mermaid_blocks` | Texto Markdown. | Markdown com blocos Mermaid suportados substituídos por SVG. |
| `collect_headings` | Tokens de títulos Markdown. | Lista de `Heading` dos níveis 1 e 2. |
| `build_toc` | Títulos e mapa de páginas. | HTML do sumário. |
| `markdown_to_html` | Markdown, URI base e mapa de páginas. | `(HTML, lista de títulos)` para renderização. |
| `normalize_text` | Texto. | Texto normalizado para comparação. |
| `extract_page_numbers` | PDF e títulos. | Dicionário de identificadores para páginas físicas. |
| `render_html_to_pdf` | Caminhos do HTML, PDF, Edge e perfil temporário. | `None`; imprime o HTML em PDF. |
| `generate_pdf` | Caminhos de Markdown, PDF e Edge. | Caminho absoluto do PDF; usa arquivos temporários e verifica estabilização do sumário. |
| `main` | Markdown, `--output` opcional e `--edge` opcional. | Código 0 ou 1; exibe o caminho gerado ou erro. |

Exemplo, em ambiente próprio, substituindo os caminhos:

```powershell
uv run python pdf\generate_report_pdf.py documento.md --output documento.pdf
```

### Testes e inicializadores

Arquivos `test_*.py` e `prefect/prefect-workers/tests/` verificam o
comportamento dos módulos com pytest ou unittest; fixtures, dados sintéticos e
asserts não fazem parte da API de produção. Os `__init__.py` identificam pacotes.
Veja [Testes](testes.md) e a seção de testes em
[Código e docstrings](codigo.md).
