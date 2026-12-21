# Pipeline integrado: cadastro, clima e apólice

## Resumo da integração

Desde esta atualização, cadastrar ou atualizar uma cidade/cultura aciona
automaticamente uma coleta climática imediata e o processamento da apólice
simulada. O cadastro continua sendo registrado no SQLite antes da coleta.

O encadeamento é:

```text
Gatilho diário às 06:00
  -> flow coletar-dados-climaticos

OU

Cadastro no Dash
  -> registrar cidade e seguro no SQLite
  -> executar coleta sob demanda

Ambos convergem em:
  -> worker consulta o clima das cidades cadastradas
  -> salvar coleta no SQLite e volume JSON
  -> Coleta Completed
  -> Automation executa processar-indenizacoes
  -> calcular decisão das apólices
  -> salvar decisões no SQLite
  -> atualizar painel e contexto
```

A coleta agendada diária continua existindo. Ela também pode ser executada
manualmente. O acionamento imediato é adicional e ocorre dentro do flow
`cadastrar-cidade-e-seguro`.

## Cadastro no painel

O callback `registrar` recebe UF, município e cultura. Ele chama
`executar_cadastro` de `dashboard/fluxo_cadastro.py`.

```python
executar_cadastro(codigo, uf, cultura, database)
```

O fluxo registra os dados pela task `registrar-cidade-e-seguro`:

```python
@task(name="registrar-cidade-e-seguro")
def registrar_cidade(codigo, uf, cultura, database):
    existente = ...
    if existente is not None:
        latitude, longitude = existente.latitude, existente.longitude
    else:
        latitude, longitude = coordenadas_geobr(codigo, uf)
    registrar_seguro(...)
```

O cadastro usa um registro por combinação `codigo_ibge + cultura`. O sistema
gera os limites simulados de precipitação e temperatura e um valor segurado
aleatório; não gera uma apólice contratual.

## Acionamento automático após o cadastro

A task `acionar-coleta-pos-cadastro` executa imediatamente o deployment de
coleta configurado no work pool:

```python
collection_run = run_deployment(
    name="coletar-dados-climaticos/coleta-climatica-diaria",
    parameters={"referencia": reference},
    timeout=300,
    poll_interval=2,
    as_subflow=False,
    tags=["calango-agro", "cadastro-on-demand"],
)
```

Após o deployment terminar como `Completed`, a Automation
`Processar indenizações após coleta concluída` inicia o deployment de
processamento da apólice. A Automation evita uma segunda chamada direta pelo
cadastro e garante que o processador rode uma única vez por conclusão válida.

Ambas as chamadas usam o dia de São Paulo:

```python
from datetime import datetime
from zoneinfo import ZoneInfo

reference = datetime.now(
    ZoneInfo("America/Sao_Paulo")
).date().isoformat()
```


## Flow completo

```mermaid
flowchart TD
    Cron["Cron diário<br/>06:00 — America/Sao_Paulo"] --> DeploymentColeta["Deployment coleta-climatica-diaria"]

    Usuario["Usuário seleciona UF, cidade e cultura"] --> Cadastro["Callback registrar no Dash"]
    Cadastro --> FlowCadastro["Flow Prefect<br/>cadastrar-cidade-e-seguro"]
    FlowCadastro --> TaskCadastro["Task registrar-cidade-e-seguro"]
    TaskCadastro --> Existe{"Cidade já cadastrada?"}

    Existe -->|"Não"| Geobr["Consultar geobr"]
    Geobr --> Coordenadas["Latitude e longitude"]
    Existe -->|"Sim"| Reutilizar["Reutilizar coordenadas"]

    Coordenadas --> Validar["Validar município e cultura"]
    Reutilizar --> Validar
    Validar --> Seguro["Gerar apólice simulada"]

    Seguro --> TabelaCadastro["SQLite: cadastro_municipios"]
    Seguro --> TabelaSeguro["SQLite: seguros_simulados"]
    TabelaCadastro --> Carteira["Atualizar carteira.csv"]
    TabelaSeguro --> Carteira

    Carteira --> Trigger["Task<br/>acionar-coleta-pos-cadastro"]
    Trigger --> DeploymentColeta

    DeploymentColeta --> FlowColeta["Flow<br/>coletar-dados-climaticos"]
    FlowColeta --> Policies["Ler apólices do SQLite"]
    Policies --> Municipios["Agrupar municípios únicos"]
    Municipios --> Tasks["Tasks capturar_municipio"]

    Tasks --> OpenMeteo["Open-Meteo / API FastAPI"]
    Tasks --> OWM["OpenWeatherMap"]
    OpenMeteo --> ValidarClima["Validar temperatura e chuva"]
    OWM --> ValidarClima

    ValidarClima --> Divergencia{"Diferença > 3 °C?"}
    Divergencia -->|"Sim"| Suspeito["Marcar suspeito"]
    Divergencia -->|"Não"| Resultado["Resultado municipal"]

    Resultado --> Consolidar["Consolidar resultados e falhas"]
    Suspeito --> Consolidar
    Consolidar --> SnapshotColeta["Volume: snapshots JSON"]

    SnapshotColeta --> SQLiteColeta["SQLite: coleta_execucoes"]
    SnapshotColeta --> SQLiteClima["SQLite: clima_observado"]
    SnapshotColeta --> SQLiteFalhas["SQLite: coleta_falhas"]

    SQLiteColeta --> FalhaLimite{"Mais de 20% falharam?"}
    FalhaLimite -->|"Sim"| Failed["Coleta Failed"]
    FalhaLimite -->|"Não"| Completed["Coleta Completed"]

    Completed --> Automation["Automation<br/>Processar após coleta concluída"]
    Automation --> DeploymentApolice["Deployment processar-indenizacoes"]
    DeploymentApolice --> FlowApolice["Flow processar-indenizacoes"]
    FlowApolice --> LerColeta["Ler coletas/latest.json"]
    LerColeta --> Calcular["Task calcular_decisoes"]

    Calcular --> Comparar["Comparar temperatura e chuva"]
    Comparar --> Normal["Normal"]
    Comparar --> Alerta["Alerta"]
    Comparar --> Critico["Crítico"]
    Comparar --> Revisao["Conferência manual"]

    Normal --> Decisoes["SQLite: apolice_decisoes"]
    Alerta --> Decisoes
    Critico --> Decisoes
    Revisao --> Decisoes

    Decisoes --> Painel["Atualizar painel e contexto"]
```

## Captura climática persistida

O flow `coletar-dados-climaticos` grava dados em duas formas:

| Destino | Conteúdo |
|---|---|
| Volume JSON | Snapshots completos versionados e `latest.json`. |
| `coleta_execucoes` | Resumo da execução, data, contagens e estado. |
| `clima_observado` | Temperatura das fontes, diferença, suspeita e chuvas. |
| `coleta_falhas` | Município e mensagem controlada da falha. |

Os dados são gravados no arquivo `calango.sqlite3` compartilhado:

```text
dashboard: /app/data/calango.sqlite3
worker: /opt/prefect/carteira/calango.sqlite3
host: ../../data/calango.sqlite3
```

Os dois caminhos apontam para o mesmo bind mount. Workers gravam em modo
leitura/escrita; o SQLite usa timeout, `busy_timeout` e WAL para reduzir
conflitos entre processos.

## Processamento da apólice

O flow `processar-indenizacoes` lê o snapshot mais recente da coleta e calcula:

- indenização simulada;
- alerta;
- conferência manual;
- motivo da decisão;
- fator aplicado;
- precipitação prevista em sete dias.

Os registros são gravados em `apolice_decisoes`, associados à run de coleta
pela `collection_run_id`.

## Relatório PDF

O relatório continua sendo um pipeline diferente. Ele monta um snapshot
temporário, chama o agente, gera HTML/PDF com Playwright e registra metadados
na tabela `relatorios_gerados`.

Essa tabela guarda identificador, data, estado, cidade, cultura, tamanho do
PDF e erro genérico. Os bytes do PDF não são inseridos no SQLite.

## Estados de falha

Se a coleta não ficar `Completed`, o flow de cadastro encerra com uma falha
porque o processamento da apólice não deve ser iniciado sem a coleta válida.

Se mais de 20% dos municípios falharem:

```text
coleta -> Failed
snapshot parcial -> SQLite
processamento da apólice -> não acionado
conferência -> necessária
```

Falha no cadastro ou na execução da coleta é apresentada pelo callback do
painel. O cadastro já persistido não é revertido automaticamente.

## Atualização da interface

Após a conclusão, o callback incrementa `cadastro-versao`, atualiza municípios
e culturas e consulta novamente a API climática para o painel.

O fluxo não grava o desenho do layout no SQLite; registra apenas dados
operacionais e o contexto necessário à plataforma.

## Verificação observada em 21/12/2026

Uma execução controlada foi realizada pela cidade já cadastrada
`3500204 - Adolfo/SP`.

### Runs confirmadas

| Run | Flow | Estado |
|---|---|---|
| `annoying-crane` | `cadastrar-cidade-e-seguro` | Completed |
| `honored-mandrill` | `coletar-dados-climaticos` | Completed |
| `incredible-hamster` | `processar-indenizacoes` | Completed |

### Tasks do cadastro

| Task | Estado |
|---|---|
| `registrar-cidade-e-seguro` | Completed |
| `acionar-coleta-pos-cadastro` | Completed |

### Persistência confirmada

A coleta mais recente registrou:

```text
24 municípios
0 falhas
estado: Completed
```

O SQLite compartilhou a coleta e as decisões:

| Tabela | Evidência |
|---|---|
| `coleta_execucoes` | A coleta recebeu run, data, contagens e estado. |
| `coleta_falhas` | Nenhuma falha na execução controlada. |
| `clima_observado` | Dados climáticos persistidos por município. |
| `apolice_decisoes` | Decisões ligadas ao `collection_run_id` da coleta. |

A causa anterior de falha do OpenWeatherMap — HTTP 401 — foi tratada como
indisponibilidade de fonte secundária. A coleta permanece válida pelo
Open-Meteo e o município fica marcado para revisão manual quando não houver
comparação entre as duas fontes.
