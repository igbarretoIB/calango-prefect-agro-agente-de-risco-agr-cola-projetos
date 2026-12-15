# Código, módulos e docstrings

Esta referência é gerada pelo plugin **mkdocstrings** a partir dos módulos
Python copiados para a imagem de documentação. As descrições vêm das
docstrings Google presentes no código; `show_source` também disponibiliza a
implementação de cada membro incluído.

Use esta página para relacionar regras documentadas com a implementação. A
suíte de testes, comandos e resultados observados está em
[Testes](testes.md) e [Evidências](evidencias.md).
Para uma visão por arquivo, com entradas, saídas e efeitos, consulte
[Scripts Python](scripts_python.md).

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

::: dashboard.servicos
    options:
      members:
        - consultar_clima
        - montar_contexto
        - desvio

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

::: agente.chat
    options:
      members:
        - responder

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

::: dashboard.fluxo_relatorio
    options:
      members:
        - recuperar_dados
        - redigir_analise
        - gerar_documento
        - fluxo_relatorio
        - executar_fluxo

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
