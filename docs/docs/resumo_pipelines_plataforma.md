# Resumo dos pipelines da plataforma

## Visão geral

A plataforma Calango Agro possui quatro pipelines Prefect, além do chatbot,
que usa LangChain/Groq diretamente pelo processo do painel.

| Pipeline | Gatilho | Resultado | Persistência |
|---|---|---|---|
| Cadastro | Usuário cadastra ou atualiza cidade/cultura no Dash | Cadastro, apólice simulada e coleta sob demanda | SQLite |
| Captura climática | Cron às 06:00, execução manual ou cadastro sob demanda | Dados climáticos da execução | SQLite e JSON |
| Cálculo da apólice | Automation após coleta `Completed` | Alerta, indenização simulada ou revisão manual | SQLite e JSON |
| Relatório PDF | Solicitação do usuário no Dash | PDF com análise e gráficos | Metadados no SQLite; PDF em memória |
| Chatbot | Pergunta do usuário | Resposta sobre clima, produtividade ou seguro | Histórico temporário no navegador |

O chatbot não é um flow do Prefect.

## Fluxo integrado completo

```text
Usuário cadastra cidade/cultura
  -> salva cidade e apólice no SQLite
  -> inicia coleta climática sob demanda

OU

Cron diário às 06:00
  -> inicia coleta climática automaticamente

Execução da coleta
  -> consulta Open-Meteo e OpenWeatherMap
  -> falhas <= 20%: Completed
  -> falhas > 20%: Failed
  -> dados e falhas são registrados no SQLite

Coleta Completed
  -> Automation inicia o cálculo das apólices
  -> apólices cadastradas são classificadas
  -> decisões são gravadas no SQLite

Usuário solicita relatório
  -> agente gera análise
  -> Playwright gera PDF
  -> metadados são gravados no SQLite
```

```mermaid
flowchart TD
    Cron["Cron diário<br/>06:00 - America/Sao_Paulo"] --> Coleta
    Usuario["Usuário cadastra cidade/cultura"] --> Cadastro
    Cadastro --> Coleta["Deployment coleta-climatica-diaria"]
    Coleta --> Captura["Flow coletar-dados-climaticos"]
    Captura --> SQLiteColeta["Dados climáticos no SQLite"]
    Captura --> JSONColeta["Snapshots JSON"]
    Captura --> Estado{"Estado da coleta?"}
    Estado -->|"Falhas > 20%"| Failed["Failed"]
    Estado -->|"Falhas <= 20%"| Completed["Completed"]
    Completed --> Automation["Automation"]
    Automation --> Apolice["Flow processar-indenizacoes"]
    Apolice --> SQLApolice["Decisões no SQLite"]
    SQLApolice --> Dash["Atualização do painel"]
```

## Pipeline 1: cadastro de cidade e cultura

### Gatilho

O usuário seleciona UF, município e cultura no painel e clica em cadastrar ou
atualizar.

### Flow

| Flow | Responsabilidade |
|---|---|
| `cadastrar-cidade-e-seguro` | Coordena o cadastro e inicia a coleta sob demanda |

### Tasks

| Task | Responsabilidade |
|---|---|
| `registrar-cidade-e-seguro` | Consulta geobr, coordena a gravação e gera a apólice |
| `acionar-coleta-pos-cadastro` | Executa o deployment climático imediatamente |

### Fluxo

```mermaid
flowchart TD
    Inicio["Usuário seleciona UF, município e cultura"] --> Validar["Validação no Dash"]
    Validar --> Flow["Flow cadastrar-cidade-e-seguro"]
    Flow --> Task["Task registrar-cidade-e-seguro"]
    Task --> Cadastrado{"Cidade já cadastrada?"}
    Cadastrado -->|"Não"| Geobr["Consultar geobr"]
    Cadastrado -->|"Sim"| Coordenadas["Reutilizar coordenadas"]
    Geobr --> Coordenadas
    Coordenadas --> Seguro["Gerar apólice simulada"]
    Seguro --> SQLite1["cadastro_municipios"]
    Seguro --> SQLite2["seguros_simulados"]
    SQLite1 --> CSV["Atualizar carteira.csv"]
    SQLite2 --> CSV
    CSV --> Trigger["Task acionar-coleta-pos-cadastro"]
    Trigger --> Coleta["Executar deployment climático"]
```

### Valores simulados

| Campo | Intervalo |
|---|---|
| Precipitação mínima | 5 a 10 mm |
| Temperatura máxima | 30 a 45 °C |
| Valor segurado | R$ 2.000 a R$ 5.000 |

Esses valores não representam contrato, premiação ou cobertura real.

## Pipeline 2: captura climática

### Gatilhos

- Deployment diário às 06:00 no timezone `America/Sao_Paulo`.
- Execução manual pelo Prefect.
- Execução imediata pelo cadastro de cidade/cultura.

### Deployment

| Deployment | Configuração |
|---|---|
| `coleta-climatica-diaria` | Cron `0 6 * * *` |
| Timezone | `America/Sao_Paulo` |
| Work pool | `encontro-05` |

### Flow

| Flow | Responsabilidade |
|---|---|
| `coletar-dados-climaticos` | Obtém municípios, executa tasks concorrentes e salva resultados |

### Tasks

| Task | Responsabilidade |
|---|---|
| `capturar_municipio` | Consulta Open-Meteo e OpenWeatherMap |
| `salvar_coleta` | Gera snapshot JSON da execução |

### Fluxo

```mermaid
flowchart TD
    Gatilho["Cron, execução manual ou cadastro"] --> Flow["Flow coletar-dados-climaticos"]
    Flow --> Politicas["Carregar apólices do SQLite"]
    Politicas --> Municipios["Agrupar municípios únicos"]
    Municipios --> Tarefas["Task capturar_municipio.submit"]
    Tarefas --> OpenMeteo["Open-Meteo"]
    Tarefas --> Secret["Secret Block OpenWeather"]
    Secret --> OWM["OpenWeatherMap"]
    OpenMeteo --> Validar["Validar dados"]
    OWM --> Validar
    Validar -->|"Sucesso"| Resultado["Resultado municipal"]
    Validar -->|"Falha temporária"| Retry["Retry: 2 vezes, 15 segundos"]
    Retry --> Tarefas
    Validar -->|"Falha definitiva"| Falha["Registrar falha municipal"]
    Resultado --> Divergencia{"Diferença > 3 °C?"}
    Divergencia -->|"Sim"| Suspeito["Marcar suspeito"]
    Divergencia -->|"Não"| Consolidar
    Suspeito --> Consolidar["Consolidar resultados"]
    Falha --> Consolidar
    Consolidar --> JSON["Salvar snapshot JSON"]
    JSON --> SQLite["Salvar na base compartilhada"]
    SQLite --> Limite{"Mais de 20% falharam?"}
    Limite -->|"Sim"| Failed["Flow Failed"]
    Limite -->|"Não"| Completed["Flow Completed"]
```

### Persistência climática no SQLite

| Tabela | Informações |
|---|---|
| `coleta_execucoes` | Run, data, total de municípios, falhas e estado |
| `clima_observado` | Temperaturas, diferença, suspeita e chuva |
| `coleta_falhas` | Município e erro da coleta |

## Pipeline 3: cálculo da apólice

### Gatilho

Somente uma coleta `Completed` inicia a Automation.

### Flow

| Flow | Responsabilidade |
|---|---|
| `processar-indenizacoes` | Lê a coleta e calcula decisões das apólices |

### Task

| Task | Responsabilidade |
|---|---|
| `calcular_decisoes` | Classifica clima, calcula fator e gera registros |

### Fluxo

```mermaid
flowchart TD
    Completed["Coleta Completed"] --> Automation["Automation<br/>Processar após coleta concluída"]
    Automation --> Flow["Flow processar-indenizacoes"]
    Flow --> Latest["Ler coletas/latest.json"]
    Latest --> Task["Task calcular_decisoes"]
    Task --> Falha{"Município falhou ou está ausente?"}
    Falha -->|"Sim"| Revisao["Conferência manual"]
    Falha -->|"Não"| Suspeita{"Diferença de temperatura > 3 °C?"}
    Suspeita -->|"Sim"| Revisao
    Suspeita -->|"Não"| Temperatura["Classificar temperatura"]
    Temperatura --> Chuva["Classificar chuva em 7 dias"]
    Chuva --> Pior["Pior risco"]
    Pior -->|"Normal"| Normal["Fator 0%"]
    Pior -->|"Alerta"| Alerta["Fator 10%"]
    Pior -->|"Crítico"| Critico["Fator 20%"]
    Normal --> Valor["Calcular indenização"]
    Alerta --> Valor
    Critico --> Valor
    Valor --> SQLite["Salvar apolice_decisoes"]
    Revisao --> SQLite
```

### Resultado da apólice

| Decisão | Fator |
|---|---|
| Normal | 0% |
| Alerta | 10% |
| Crítico | 20% |

```text
Valor da indenização simulada = valor segurado × fator
```

### Persistência

| Tabela | Informações |
|---|---|
| `apolice_decisoes` | Apólice, município, cultura, nível, fator e indenização |

## Pipeline 4: relatório PDF

### Gatilho

O usuário solicita o relatório no painel Dash.

### Flow

| Flow | Responsabilidade |
|---|---|
| `gerar-relatorio-agroclimatico` | Recupera dados, solicita análise e gera PDF |

### Tasks

| Task | Responsabilidade |
|---|---|
| `recuperar-dados-do-painel` | Recupera snapshot e gráficos temporários |
| `redigir-analise-do-agente` | Solicita análise ao LangChain/Groq |
| `gerar-pdf` | Monta HTML e imprime PDF com Chromium |

### Fluxo

```mermaid
flowchart TD
    Usuario["Usuário solicita relatório"] --> Validar["Validar PREFECT_API_URL"]
    Validar --> UUID["Criar identificador temporário"]
    UUID --> Store["Guardar snapshot e gráficos em memória"]
    Store --> Flow["Flow gerar-relatorio-agroclimatico"]
    Flow --> Recuperar["Task recuperar-dados-do-painel"]
    Recuperar --> Agente["Task redigir-analise-do-agente"]
    Agente --> LangChain["LangChain"]
    LangChain --> Groq["Groq"]
    Groq --> Analise["Análise textual"]
    Recuperar --> PDF["Task gerar-pdf"]
    Analise --> PDF
    PDF --> HTML["Montar HTML e CSS"]
    HTML --> Plotly["Incorporar gráficos Plotly"]
    Plotly --> Playwright["Playwright / Chromium"]
    Playwright --> A4["Gerar PDF A4"]
    A4 --> Limpar["Remover snapshot temporário"]
    Limpar --> Download["Devolver PDF ao navegador"]
```

### Persistência

| Tabela | Conteúdo |
|---|---|
| `relatorios_gerados` | Run, estado, município, cultura, tamanho do PDF e erro |

O PDF binário não é armazenado no SQLite.

## Chatbot

O chatbot não é um flow nem uma task do Prefect.

```mermaid
flowchart LR
    Usuario["Usuário"] --> Dash["Callback do Dash"]
    Dash --> Contexto["Contexto da cidade/cultura"]
    Contexto --> LangChain["LangChain Agent"]
    LangChain --> Groq["Groq / ChatGroq"]
    Groq --> Resposta["Resposta"]
    Resposta --> Dash
    LangChain -. opcional .-> LangSmith["LangSmith"]
```

O chatbot não possui deployment, work pool, retries próprios ou estado
registrado como flow Prefect. Seu histórico é temporário no navegador.

## Estados de falha dos pipelines

| Situação | Resultado |
|---|---|
| Cadastro falhou | Dados não são considerados atualizados |
| Coleta com até 20% de falhas | Estado `Completed` |
| Coleta com mais de 20% de falhas | Estado `Failed` |
| Coleta falhou em um município | Conferência manual |
| Temperaturas divergiram em mais de 3 °C | Conferência manual |
| Apólice Normal, Alerta ou Crítico | Registro da decisão no SQLite |
| PDF falhou | Registro `Failed` em `relatorios_gerados` |

## Fluxo resumido para apresentação

```text
Cadastro no Dash
  -> salva cidade e apólice no SQLite
  -> inicia coleta climática sob demanda

Cron diário às 06:00
  -> inicia coleta climática automaticamente

Coleta
  -> Open-Meteo + OpenWeatherMap
  -> <= 20% falhas: Completed
  -> > 20% falhas: Failed

Completed
  -> Automation inicia processamento
  -> calcula apólices das cidades cadastradas
  -> salva decisões no SQLite

Solicitação do usuário
  -> relatório PDF
  -> LangChain/Groq gera análise
  -> Playwright gera o PDF

Chatbot
  -> execução direta no Dash
  -> não usa Flow ou Task Prefect
```

## Evidência da integração sob demanda

Uma execução controlada confirmou a sequência real no Prefect:

```text
cadastrar-cidade-e-seguro
  -> registrar-cidade-e-seguro: Completed
  -> acionar-coleta-pos-cadastro: Completed

coletar-dados-climaticos
  -> 24 municípios consultados
  -> 0 falhas
  -> Completed

processar-indenizacoes
  -> Automation acionada
  -> Completed
  -> decisões gravadas no SQLite
```
