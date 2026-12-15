# Implementação passo a passo

Esta página apresenta os componentes do Calango Agro atual e aponta para as
instruções e validações correspondentes.

## 1. Bases e cadastro

Os dados climáticos e de rendimento estadual são preparados para SQLite. O
cadastro combina município e cultura; cada combinação recebe limites e valor
de seguro simulados. A base, as origens e os procedimentos de importação estão
em [Bases climáticas e IBGE](bases_de_dados.md) e
[Seguro simulado](seguros_simulados.md).

## 2. Clima e painel

A API FastAPI consulta dados meteorológicos e disponibiliza séries históricas
e previsão. O Dash apresenta cadastro, filtros, indicadores, gráficos, mapa e
alertas. Veja [APIs](api.md), [Componentes](componentes.md) e
[Guia do usuário](guia_do_usuario.md).

## 3. Seguro, agente e relatório

Os limites simulados são comparados aos dados disponíveis para apresentar
status e estimativas de indenização. O agente LangChain usa o contexto
selecionado; o PDF do painel reúne as informações e a análise solicitada.
Esses resultados são demonstrativos, não contratos ou laudos. Detalhes e
limitações estão em [Seguro simulado](seguros_simulados.md) e
[Guia do usuário](guia_do_usuario.md#11-painel-agroclimatico-local).

## 4. Orquestração e persistência

O Prefect participa dos fluxos de cadastro e relatório do painel. O pipeline
climático também coleta dados por município, armazena snapshots e processa
decisões em flow separado. Seus deployments e Automation exigem configuração
específica. Consulte [Flows e dados](flows.md) e o
[guia ilustrado do Prefect](guia_prefect.md).

## 5. Execução e verificação

Os serviços são definidos nos arquivos Docker Compose; o MkDocs publica esta
documentação. Os comandos estão em [Docker e Docker Compose](docker.md) e no
[Guia do usuário](guia_do_usuario.md). Resultados observados, incluindo seus
limites, estão em [Evidências](evidencias.md) e
[Verificações Docker observadas](verificacao_docker.md). Para executar novas
verificações sem interferir em serviços compartilhados, consulte o
[roteiro operacional](operacao_testes.md).
