# Código, módulos e docstrings

Esta referência é gerada pelo plugin **mkdocstrings** a partir dos módulos
Python copiados para a imagem de documentação. As descrições vêm das
docstrings no formato Google presentes no código. Nelas, `Args` descreve
parâmetros, `Returns` descreve resultados e `Raises` registra falhas
esperadas. `show_source` também disponibiliza a implementação de cada membro
incluído. Comentários de implementação não são extraídos automaticamente;
as regras e limitações importantes são resumidas nas seções desta página e
em [Scripts Python](scripts_python.md).

Use esta página para relacionar regras documentadas com a implementação. A
suíte de testes, comandos e resultados observados está em
[Testes](testes.md) e [Evidências](evidencias.md).
Para uma visão por arquivo, com entradas, saídas e efeitos, consulte
[Scripts Python](scripts_python.md).

## Módulos Dash e PDF {#modulos-dash-pdf}

Use estes atalhos quando quiser ir direto ao código que constrói o painel ou
gera o relatório:

- [Interface, componentes e callbacks: `dashboard.app`](#modulo-dashboard-app).
- [Orquestração do relatório: `dashboard.fluxo_relatorio`](#modulo-dashboard-fluxo-relatorio).
- [HTML e impressão do PDF: `dashboard.relatorio`](#modulo-dashboard-relatorio).

## Base analítica e cadastro

`dataset` importa as fontes em transação; `municipios` mantém o cadastro
separado e calcula geometrias; `indicadores` consulta os valores agregados.
Os critérios e limitações estão em [Componentes](componentes.md).

::: src.dataset
    options:
      members:
        - create_schema
        - optional_number
        - yield_unit
        - import_climate
        - productivity_rows
        - rebuild_database
        - main

::: src.municipios
    options:
      members:
        - Municipio
        - abrir_base
        - preparar_cadastro
        - catalogo
        - importar_municipios_carteira
        - garantir_municipio_padrao
        - coordenadas_geobr
        - centroide_geobr
        - limite_geobr
        - cadastrar
        - cadastrados

::: src.indicadores
    options:
      members:
        - culturas
        - produtividade
        - referencia_estadual

### Carteira e classificação de risco

::: src.carteira
    options:
      members:
        - preparar_esquema
        - preparar_carteira
        - registrar_seguro
        - seguros

::: src.risco
    options:
      members:
        - classificar_temperatura
        - classificar_precipitacao
        - combinar_riscos
        - avaliar_risco

## Painel e preparação de dados

Os callbacks de cadastro, seleção, consulta, mapa, conversa e relatório são
definidos dentro de `criar_app`. Eles validam a seleção antes de usar o
contexto. As funções de visualização são compartilhadas com o relatório.

### `dashboard.servicos`: API e contexto climático {#modulo-dashboard-servicos}

::: dashboard.servicos
    options:
      members:
        - consultar_clima
        - montar_contexto
        - desvio

### `dashboard.app`: interface Dash e visualizações {#modulo-dashboard-app}

O módulo contém a criação do layout, os callbacks, os cartões de previsão,
os alertas simulados, o mapa e os gráficos. Os callbacks são funções locais
de `criar_app`; a lista de funções documentadas abaixo cobre os helpers
reutilizáveis. Para a explicação de cada callback, consulte
[Painel Calango Agro](dashboard.md).

::: dashboard.app
    options:
      members:
        - icone
        - texto_numero
        - selecao_cadastrada
        - painel_risco
        - condicao_climatica
        - previsao_semana
        - grafico_mapa
        - mapa_nasa_html
        - grafico_clima
        - grafico_vento
        - grafico_produtividade
        - visualizacoes
        - renderizar_conversa
        - criar_app
        - main

## Agente e relatório do painel

`responder` recebe apenas o contexto selecionado; o fluxo do relatório é
distinto dos flows de apólices descritos adiante.

### `agente.chat`: agente de respostas

::: agente.chat
    options:
      members:
        - responder
        - ConfiguracaoLangSmithError

### Destino e traces operacionais

O módulo valida o destino LangSmith a partir das variáveis de ambiente.
O context manager `rastrear_operacao` envolve somente os cálculos locais de
seguro e PDF; o agente conversacional cria traces LangChain próprios. Em caso
de falha local, o trace operacional informa uma falha genérica e preserva a
exceção original na aplicação.

::: agente.rastreamento
    options:
      members:
        - ConfiguracaoLangSmithError
        - configurar_destino
        - rastrear_operacao

::: agente.seguro
    options:
      members:
        - responder_seguro

::: dashboard.fluxo_cadastro
    options:
      members:
        - registrar_cidade
        - fluxo_cadastro
        - executar_cadastro

### `dashboard.fluxo_relatorio`: orquestração do PDF {#modulo-dashboard-fluxo-relatorio}

Recupera o recorte temporário, solicita a análise ao agente e delega a
renderização do arquivo à task de PDF. Veja também
[Geração detalhada do relatório PDF](relatorio_pdf.md).

::: dashboard.fluxo_relatorio
    options:
      members:
        - recuperar_dados
        - redigir_analise
        - gerar_documento
        - fluxo_relatorio
        - executar_fluxo

### `dashboard.relatorio`: montagem do HTML e do PDF {#modulo-dashboard-relatorio}

Este é o módulo que produz as tabelas, converte a análise Markdown, incorpora
as figuras Plotly e imprime o HTML com Chromium/Playwright.

::: dashboard.relatorio
    options:
      members:
        - montar_html
        - gerar_pdf

## API FastAPI

O módulo define modelos de resposta, endpoints, validações e tratamento de
falhas da integração Open-Meteo.

::: api
    options:
      members: []

::: api.app
    options:
      members:
        - app
        - DailyRain
        - WeatherSummary
        - _finite_number
        - _weather_code
        - health
        - get_weather

## Deployments e Automation

::: deploy
    options:
      members:
        - register_indemnity_automation

## Flows Prefect e regras

### Coleta e processamento

::: flows
    options:
      members: []

::: flows.clima
    options:
      members:
        - _reference_date
        - _finite_temperature
        - _fetch_openweather_temperature
        - capturar_municipio
        - salvar_coleta
        - coletar_dados_climaticos
        - calcular_decisoes
        - processar_indenizacoes

### Regras de negócio

::: flows.logic
    options:
      members:
        - municipality_key
        - load_policies
        - load_policies_database
        - unique_municipalities
        - failure_rate_exceeded
        - temperature_is_suspicious
        - decide_policies

### Snapshots e persistência

::: flows.storage
    options:
      members:
        - data_root
        - _write_json_atomically
        - save_snapshot
        - load_latest_snapshot

## Código dos testes

As classes abaixo são os mesmos testes executados com `unittest`. A referência
mostra métodos de preparação, funções de teste, fixtures e asserts.

::: tests
    options:
      members: []

### Testes da API

::: tests.test_api
    options:
      members:
        - WeatherApiTests

### Testes de falha do flow de coleta

::: tests.test_collection_flow
    options:
      members:
        - municipality
        - successful_result
        - CollectionFlowTests

### Testes das regras de decisão

::: tests.test_logic
    options:
      members:
        - policy
        - PipelineLogicTests

### Teste de segurança do OpenWeatherMap

::: tests.test_openweathermap
    options:
      members:
        - OpenWeatherSecurityTests

### Testes dos snapshots

::: tests.test_storage
    options:
      members:
        - SnapshotStorageTests

## PDF e ferramentas de documentação

### Cobertura de testes

O script executa pytest primeiro, retorna seu código de falha e só abre o
relatório HTML se a execução tiver sucesso. `--headless` fecha o Chromium
após carregar o relatório; sem a opção, aguarda o fechamento da janela.

::: scripts.coverage_report
    options:
      members:
        - main

### Diagnóstico local do LangSmith

O diagnóstico apresenta os nomes e o estado das variáveis sem exibir a chave
de API. Ele verifica o endereço de agente e identifica destinos de projeto
conflitantes sem criar um cliente ou enviar uma requisição.

::: scripts.diagnostico_langsmith
    options:
      members:
        - diagnosticar

### Gerador de relatório PDF

::: pdf.generate_report_pdf
    options:
      members:
        - Heading
        - find_edge
        - build_cover
        - render_mermaid_flowchart
        - render_mermaid_blocks
        - collect_headings
        - build_toc
        - markdown_to_html
        - normalize_text
        - extract_page_numbers
        - render_html_to_pdf
        - generate_pdf
        - main

### Teste da capa do PDF

::: pdf.tests.test_generate_report_pdf
    options:
      members:
        - ReportCoverTests

### Servidor local do MkDocs

::: serve_docs
    options:
      members:
        - aguardar_servidor
        - abrir_com_playwright
        - main
