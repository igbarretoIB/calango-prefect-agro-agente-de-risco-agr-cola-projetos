# Prefect: conceitos, módulos e funções principais

Este módulo apresenta o Prefect 3.7.6 do ponto de vista de quem precisa
entender, criar, executar, agendar e acompanhar workflows em Python. Os exemplos
usam operações pequenas para poderem ser copiados e adaptados. Os exemplos da
seção final mostram como os conceitos aparecem neste projeto.

> **Escopo:** “principais módulos e funções” significa as APIs usadas com mais
> frequência na construção e operação de workflows. O Prefect possui muitas
> integrações e APIs especializadas; a referência oficial lista o conteúdo
> completo da versão instalada.

## 1. O que é Prefect?

Prefect é uma plataforma de orquestração de workflows. Ela conecta funções
Python a um ciclo de execução observável: registra cada execução, acompanha
estados e logs, agenda trabalhos, aplica políticas de retry e permite acionar
execuções remotamente.

Prefect **não substitui** a lógica de negócio, as APIs de dados, o banco da
aplicação ou o ambiente de execução. O código Python continua fazendo o
trabalho; o Prefect organiza quando, onde e sob quais regras esse código roda.
Um workflow pode começar localmente, e depois receber deployments, workers e
agendamentos sem reescrever a lógica central.

### Problemas que resolve

- Execuções manuais difíceis de repetir: registrar código como flow e criar
  deployments executáveis pela UI, CLI ou API.
- Falhas transitórias: repetir tasks automaticamente e registrar as tentativas.
- Trabalhos demorados: executar tasks independentes concorrentemente.
- Baixa visibilidade: consultar estado, duração, logs e dependências no Prefect
  UI.
- Agendamentos dispersos: declarar cron/intervalos junto à configuração do
  deployment.
- Integrações com credenciais: guardar configuração em Blocks, inclusive
  Secrets, em vez de espalhá-la pelo código.
- Reação a eventos: usar Automations para iniciar outro deployment, notificar
  alguém ou tomar outras ações.

## 2. Vocabulário essencial

| Conceito | Significado |
|---|---|
| **Flow** | Workflow representado por uma função Python decorada com `@flow`. Define a execução de nível mais alto e pode chamar tasks e outros flows. |
| **Flow run** | Uma execução concreta de um flow, com ID, horário, parâmetros, estado e logs próprios. |
| **Task** | Unidade de trabalho decorada com `@task`. Pode ter retry, estado, logs e execução concorrente. |
| **Task run** | Uma execução concreta de uma task. |
| **Deployment** | Registro remoto de um flow: identifica o código e informa ao Prefect como, onde e quando criar flow runs. |
| **Schedule** | Regra de calendário que cria flow runs em horários definidos. Um deployment pode ser iniciado manualmente ou por Automation também. |
| **Work pool** | Interface que liga deployments ao tipo de infraestrutura que executará flows, por exemplo, processos, Docker ou Kubernetes. |
| **Work queue** | Fila lógica dentro de um work pool, útil para separar e priorizar trabalho. |
| **Worker** | Processo que consulta um work pool e inicia flow runs no ambiente correspondente. |
| **Prefect Server/API** | Serviço de orquestração que guarda metadados e estados, disponibiliza a API e serve a UI. Não é, por si só, o worker que executa o código do flow. |
| **Block** | Configuração tipada e reutilizável, armazenada no backend Prefect; pode encapsular uma integração ou um segredo. |
| **Variable** | Valor simples compartilhado no backend. Serve para configuração não sensível, não para credenciais. |
| **Automation** | Regra que observa eventos/condições e executa ações, como iniciar um deployment quando um flow termina em `Completed`. |

### Arquitetura mental

```mermaid
flowchart LR
    Dev[Python: flows e tasks] --> Deploy[Deployment]
    Deploy --> API[Prefect API e Server]
    API --> Schedule[Schedule ou Automation]
    API --> Pool[Work pool]
    Worker[Worker] --> Pool
    Worker --> Run[Flow run na infraestrutura]
    Run --> Tasks[Task runs e estados]
    Tasks --> API
    API --> UI[Prefect UI: histórico, estado e logs]
```

O Server e os workers podem estar em máquinas diferentes. O worker precisa
conseguir acessar a API do Prefect e obter o código/dependências necessários
para executar o flow.

## 3. `@flow` e `@task`

As duas APIs fundamentais são importadas do pacote principal:

```python
from prefect import flow, task
```

### Flow: composição e limite da execução

Um flow organiza uma unidade de negócio ou pipeline. Chamar a função decorada
como uma função Python inicia um flow run:

```python
from prefect import flow

@flow(name="somar-valores", log_prints=True)
def somar_valores(valores: list[int]) -> int:
    total = sum(valores)
    print(f"Total processado: {total}")
    return total

resultado = somar_valores([10, 20, 30])
```

Argumentos da função viram **parâmetros do flow run**. O valor retornado fica
disponível ao chamador local; para compartilhar dados entre execuções, use um
armazenamento apropriado, como banco, objeto ou arquivo versionado.

Opções comuns de `@flow`:

| Opção | Uso |
|---|---|
| `name` | Nome estável e legível no UI. |
| `log_prints=True` | Encaminha `print()` para os logs do run. Prefira logging estruturado em flows maiores. |
| `retries` / `retry_delay_seconds` | Repetem o flow inteiro quando ele falha. Não substituem retries por task. |
| `timeout_seconds` | Limita o tempo de uma execução. |
| `validate_parameters` | Controla a validação dos parâmetros antes da execução. |
| `on_completion` / `on_failure` | Hooks para reagir à mudança de estado do flow. Para integração orientada a eventos entre deployments, considere Automations. |
| `task_runner` | Seleciona como as tasks submetidas por esse flow serão executadas. |

Um flow pode chamar outro flow. Essa chamada cria um **subflow run**, útil
para separar etapas que precisem de estado, logs e histórico próprios. Não é
obrigatório transformar cada função Python em flow ou task: use os decorators
quando a observabilidade ou a política de execução trouxer benefício.

### Task: unidade observável e repetível

Uma task encapsula uma operação menor, como consultar um município ou validar
uma linha:

```python
from prefect import task

@task(retries=2, retry_delay_seconds=5, log_prints=True)
def normalizar_codigo(codigo: str) -> str:
    codigo = codigo.strip()
    if not codigo:
        raise ValueError("O código não pode ficar vazio.")
    return codigo.upper()
```

Quando a task falha, Prefect registra o estado e tenta novamente conforme a
política configurada. Depois que os retries se esgotam, a falha pode ser
capturada pelo flow ou fazer o flow falhar. Capture exceções somente quando
houver tratamento explícito (por exemplo, registrar falha de uma entidade e
continuar as demais).

Opções frequentes de `@task`:

| Opção | Uso |
|---|---|
| `name` | Nome de exibição da task. |
| `retries` / `retry_delay_seconds` | Número de tentativas adicionais e intervalo entre elas. |
| `timeout_seconds` | Tempo máximo para a execução da task. |
| `log_prints=True` | Encaminha `print()` aos logs do run. |
| `cache_key_fn` / `cache_expiration` | Define quando uma execução pode reutilizar um resultado em cache. Só use cache quando a chave representar corretamente todas as entradas relevantes. |
| `persist_result` | Controla a persistência do resultado da task; configure armazenamento e retenção conforme a necessidade. Isso não substitui a persistência de negócio/auditoria. |

**Regra prática:** retry de task é indicado para erro transitório e localizado;
retry do flow repete o pipeline inteiro. Em integrações externas, configure
timeouts na própria biblioteca HTTP além das políticas Prefect.

## 4. Execução concorrente: `.submit()`, `.map()` e futures

Chamar uma task diretamente é síncrono: o chamador espera o resultado. Para
executar várias tasks sem esperar uma a uma, use `.submit()`:

```python
from prefect import flow, task

@task
def dobrar(valor: int) -> int:
    return valor * 2

@flow
def processar_lote(valores: list[int]) -> list[int]:
    futures = [dobrar.submit(valor) for valor in valores]
    return [future.result() for future in futures]
```

`.submit()` devolve um **future**, uma referência à task submetida. Chame
`.result()` quando precisar do retorno; use `.wait()` se precisar apenas
aguardar. O future não significa que a task já terminou.

Para aplicar a mesma task a uma coleção, use `.map()`:

```python
@flow
def processar_lote_com_map(valores: list[int]) -> list[int]:
    futures = dobrar.map(valores)
    return futures.result()
```

`map`/`submit` usam o task runner do flow. O runner padrão é
`ThreadPoolTaskRunner`, que executa tasks concorrentemente em threads. Isso é
útil para operações de I/O, como consultas HTTP. Para tarefas intensivas em
CPU, `ProcessPoolTaskRunner` pode oferecer isolamento por processo; Dask e Ray
oferecem opções distribuídas por meio de dependências adicionais.

**Concorrência não é sinônimo de paralelismo:** concorrência permite que várias
operações avancem sem esperar cada uma terminar; paralelismo significa executar
ao mesmo tempo em núcleos/processos distintos. O resultado depende do runner,
dos recursos disponíveis e das dependências entre tasks.

Não compartilhe entre tasks concorrentes objetos mutáveis que não sejam
thread-safe. Para esperar um conjunto sem coletar resultados individualmente,
há também `prefect.futures.wait(futures)`.

Para limitar explicitamente o número de threads ou usar processos:

```python
from prefect import flow, task
from prefect.task_runners import ThreadPoolTaskRunner

@task
def consultar(item: int) -> int:
    return item * 10

@flow(task_runner=ThreadPoolTaskRunner(max_workers=4))
def consultar_lote(itens: list[int]) -> list[int]:
    futures = [consultar.submit(item) for item in itens]
    return [future.result() for future in futures]
```

O limite é por flow run e runner; não controla sozinho quantos flow runs o
worker executa simultaneamente.

## 5. Estados, falhas e logs

Só uma execução tem estado: `flow` e `task` descrevem o trabalho; flow runs e
task runs têm histórico de estados. Os estados mais comuns são:

| Estado | Interpretação |
|---|---|
| `Scheduled` | A execução está prevista para depois, inclusive aguardando retry. |
| `Pending` | Foi criada e aguarda condições para iniciar. |
| `Running` | O código está executando. |
| `Completed` | Terminou com sucesso. |
| `Failed` | O código terminou com falha não recuperada. |
| `Crashed` | A execução foi interrompida por problema de infraestrutura/processo. |
| `Cancelled` | Foi cancelada intencionalmente. |

Os tipos de estado alimentam a orquestração. Por exemplo, a Automation deste
projeto exige `Completed`; um estado `Failed` não satisfaz o gatilho.
`AwaitingRetry` representa uma execução aguardando outra tentativa. Consulte
os detalhes do run no UI para diferenciar erro de código, falha externa e
problema no worker.

### Logging

Dentro de uma task ou flow, `get_run_logger()` associa mensagens ao run:

```python
from prefect import flow
from prefect.logging import get_run_logger

@flow
def conferir_lote() -> None:
    logger = get_run_logger()
    logger.info("Iniciando conferência")
    logger.warning("Um registro precisa de revisão manual")
```

O logger de run deve ser usado dentro do contexto de uma execução Prefect.
Fora desse contexto, use logging Python normal. Não registre credenciais,
URLs que contenham tokens, nem respostas completas de APIs que possam
conter dados sensíveis.

## 6. Deployments, schedules, work pools e workers

Um flow decorado pode rodar localmente sem deployment. Para execuções remotas,
agendamento ou controle via UI/API, crie um deployment. Ele descreve a
configuração da execução, mas não é o processo que executa o flow.

### Formas comuns de execução

- **Execução direta:** chamar `meu_flow()` durante desenvolvimento ou em um
  script.
- **`.serve()`:** cria/serve um deployment e mantém um processo Python ativo
  escutando o Prefect Server; opção simples para infraestrutura persistente.
- **`.deploy()` / `prefect deploy`:** registra deployment associado a um work
  pool, adequado a configuração de infraestrutura e execução por workers.

Este projeto usa `.deploy()` com o work pool `encontro-05` e worker do tipo
`process`. Em Prefect 3.7.6, o cron e o timezone são representados por um objeto
`CronSchedule`, em vez de passar `timezone=` diretamente a `.deploy()`:

```python
from prefect.client.schemas.schedules import CronSchedule

deployment_id = meu_flow.deploy(
    name="meu-flow-diario",
    work_pool_name="encontro-05",
    schedules=[
        CronSchedule(
            cron="0 6 * * *",
            timezone="America/Sao_Paulo",
        )
    ],
)
```

Cron tem cinco campos: minuto, hora, dia do mês, mês e dia da semana. O timezone
é parte importante da regra: sem ele, o horário pode ser interpretado em outro
fuso conforme a configuração da plataforma.

### Work pool e worker

O **work pool** é o canal/tipo de infraestrutura. O **worker** consulta o pool
e executa os flow runs pendentes. Exemplos de tipos incluem `process`, `docker`
e `kubernetes`; os requisitos de instalação e operação variam.

No tipo `process`, o worker inicia os flow runs como processos no ambiente do
worker. Isso não é o mesmo que o `ThreadPoolTaskRunner`: o worker executa
**flow runs**, enquanto o task runner administra **tasks dentro de um flow
run**. Neste projeto, três réplicas do worker consomem deployments; tasks de
municípios são submetidas com `.submit()` pelo flow.

### Comandos CLI úteis

Os comandos abaixo são executados no ambiente que tem o Prefect instalado e
configurado para apontar ao Server correto:

```powershell
# Servidor local para desenvolvimento
prefect server start

# Exemplo de configuração de API local
$env:PREFECT_API_URL = "http://127.0.0.1:4200/api"

# Criar o pool e iniciar o worker do tipo process
prefect work-pool create encontro-05 --type process
prefect worker start --pool encontro-05

# Listar deployments, executar um e acompanhar até estado terminal
prefect deployment ls
prefect deployment run "nome-do-flow/nome-do-deployment" --watch

# Inspecionar execuções e falhas
prefect flow-run ls
prefect flow-run inspect <FLOW_RUN_ID>
prefect task-run ls --state-type FAILED
prefect flow-run logs <FLOW_RUN_ID>
```

Em Docker, Server, worker e aplicação podem usar URLs diferentes para a mesma
API (por exemplo, hostname de serviço na rede interna versus `localhost` no
navegador). `PREFECT_API_URL` precisa apontar para um endereço alcançável pelo
processo que o utiliza.

## 7. Schedules e Automations

Schedule cria flow runs por tempo (cron, intervalo ou regra recorrente).
Automation reage a eventos e condições. Um schedule pergunta **“quando?”**;
uma Automation pergunta **“o que deve acontecer quando esta condição/evento
ocorrer?”**.

Os elementos principais de uma Automation são:

1. **Trigger:** evento esperado, filtros, postura (reativa ou proativa),
   contagem e janela de tempo.
2. **Action:** o que fazer quando o gatilho é satisfeito, como executar um
   deployment ou enviar uma notificação.
3. **Automation:** nome, descrição e combinação de trigger(s)/action(s).

Exemplo simplificado do padrão empregado no projeto:

```python
from datetime import timedelta
from prefect.automations import (
    Automation,
    EventTrigger,
    Posture,
    ResourceSpecification,
    RunDeployment,
)

automation = Automation(
    name="processar-apos-coleta",
    trigger=EventTrigger(
        expect={"prefect.flow-run.Completed"},
        match_related=ResourceSpecification({
            "prefect.resource.role": "flow",
            "prefect.resource.name": "coletar-dados-climaticos",
        }),
        posture=Posture.Reactive,
        threshold=1,
        within=timedelta(0),
    ),
    actions=[
        RunDeployment(
            source="selected",
            deployment_id=deployment_indenizacao_id,
        )
    ],
)
automation.create()
```

`RunDeployment` requer o ID do deployment alvo. No projeto, a ação também
passa o horário inicial do flow de coleta como parâmetro de referência. A
configuração foi feita para disparar somente após `Completed`, não após
`Failed`. Uma Automation não substitui validação de dados nem transação: o flow
de destino deve verificar seus próprios pré-requisitos.

## 8. Blocks, Secrets e Variables

### Blocks

Um Block tem um **tipo** (schema), um **documento** (valores nomeados) e uma
classe Python que fornece acesso a esses valores/funcionalidades. Blocks podem
ser criados no UI ou no código. São úteis para credenciais, conexões e
configuração reutilizada por vários flows.

### Secret

O bloco `Secret` armazena texto sensível de modo que o valor seja mascarado na
interface/logs e protegido pelo mecanismo de armazenamento de secrets do
Prefect:

```python
from prefect.blocks.system import Secret

api_key = Secret.load("openweathermap-api-key").get()
```

O nome usado em `Secret.load()` é o nome do **documento** cadastrado em Blocks.
Para salvar/atualizar pelo SDK:

```python
Secret(value="valor-obtido-fora-do-codigo").save(
    name="openweathermap-api-key",
    overwrite=True,
)
```

Não coloque o valor literal no código ou em exemplos, não imprima `api_key`,
não envie a chave em parâmetros do flow e não a grave em `.env` do projeto.
Prefira cadastrar/rotacionar em **Blocks → Secret** no UI ou por um canal
seguro. O código deve carregar o bloco pelo nome no momento de execução.

### Variables

Variables guardam configuração simples e não sensível. A API principal é
`prefect.variables.Variable`:

```python
from prefect.variables import Variable

Variable.set("limite_alerta_mm", 5)
limite = Variable.get("limite_alerta_mm", default=5)
# Para remover:
# Variable.unset("limite_alerta_mm")
```

Use parameters quando o valor muda a cada execução; use Variable quando for
configuração compartilhada e não secreta; use Secret/Block quando houver
credenciais. Não use Variable para guardar chaves de API.

## 9. Outros módulos úteis

| Módulo | Funções/objetos comuns | Para que serve |
|---|---|---|
| `prefect` | `flow`, `task`, `unmapped` | Definir flows/tasks e configurar entradas estáticas de `.map()`. |
| `prefect.futures` | `wait` | Aguardar um conjunto de tasks submetidas. |
| `prefect.task_runners` | `ThreadPoolTaskRunner`, `ProcessPoolTaskRunner` | Escolher concorrência por threads ou processos. |
| `prefect.logging` | `get_run_logger` | Associar logs ao flow/task run atual. |
| `prefect.runtime` | `flow_run`, `task_run`, `get_logger` | Consultar metadados da execução atual e obter logger contextual. |
| `prefect.blocks.system` | `Secret` | Carregar e salvar blocos Secret. |
| `prefect.variables` | `Variable.get`, `.set`, `.unset` | Compartilhar configuração não sensível. |
| `prefect.automations` | `Automation`, `EventTrigger`, `RunDeployment` | Criar e atualizar automations pelo Python SDK. |
| `prefect.client.orchestration` | `get_client` | Acessar operações do Prefect API por SDK síncrono ou assíncrono. |
| `prefect.client.schemas.schedules` | `CronSchedule`, `IntervalSchedule`, `RRuleSchedule` | Representar schedules ao criar deployments. |
| `prefect.artifacts` | `create_markdown_artifact`, `create_table_artifact`, `create_link_artifact` | Publicar resultados legíveis na UI. |

`prefect.runtime` expõe metadados do contexto corrente. Use-os dentro de uma
função chamada por um flow/task, e trate valores ausentes quando a mesma função
também puder ser executada fora do Prefect:

```python
from prefect import flow, runtime

@flow
def registrar_contexto() -> None:
    logger = runtime.get_logger()
    logger.info("Flow run atual: %s", runtime.flow_run.id)
```

### Cliente de orquestração

Para scripts de administração que precisam ler/escrever objetos do backend, use
o cliente de alto nível antes de fazer requisições HTTP manualmente:

```python
from prefect.client.orchestration import get_client

with get_client(sync_client=True) as client:
    automations = client.read_automations_by_name("processar-apos-coleta")
    print(f"Automações encontradas: {len(automations)}")
```

O cliente usa a configuração ativa de `PREFECT_API_URL`/perfil. Dentro de flows,
prefira as APIs específicas (`Secret.load`, `Variable.get`) às chamadas
administrativas genéricas.

### Artifacts

Artifacts são saídas formatadas para leitura humana no Prefect UI, como
Markdown, tabelas, links e progresso. Use-os para resumos e indicadores; não
como substituto do armazenamento auditável dos dados completos. Exemplo de
artefato Markdown associado ao flow run:

```python
from prefect import flow
from prefect.artifacts import create_markdown_artifact

@flow
def publicar_resumo(total_municipios: int) -> None:
    create_markdown_artifact(
        key="resumo-coleta",
        markdown=f"## Coleta\nMunicípios processados: **{total_municipios}**",
        description="Resumo legível da execução atual.",
    )
```

## 10. Como o projeto usa Prefect

O projeto possui quatro flows, com duas formas distintas de execução:

| Flow | Quando é chamado | Tasks | Resultado |
|---|---|---|---|
| `cadastrar-cidade-e-seguro` | Diretamente pelo processo Dash, ao confirmar um cadastro. | `registrar-cidade-e-seguro` | Cadastro e apólice simulada em SQLite; exportação CSV. |
| `gerar-relatorio-agroclimatico` | Diretamente pelo processo Dash, ao solicitar o relatório. | `recuperar-dados-do-painel`, `redigir-analise-do-agente`, `gerar-pdf` | Bytes do PDF enviados ao navegador. |
| `coletar-dados-climaticos` | Pelo deployment agendado ou por execução manual. | `capturar_municipio`, `salvar_coleta` | Coleta com dados, falhas e apólices; snapshot JSON. |
| `processar-indenizacoes` | Pelo deployment acionado pela Automation ou por execução manual. | `calcular_decisoes` | Decisões simuladas e snapshot JSON. |

Cadastro e relatório são chamados como funções no processo do painel; não
dependem de deployment ou worker para iniciar, mas requerem `PREFECT_API_URL`.
Os deployments dos outros dois flows são registrados por
`prefect/prefect-workers/deploy.py`. Os nomes de tasks acima refletem os
decoradores; na coleta e no processamento são usados os nomes das funções.
Não execute deployments ou altere agendamentos em ambiente compartilhado sem
autorização.

### 10.1 Cadastro de cidade e seguro

**Origem da chamada:** em `dashboard/app.py`, o callback `registrar` valida UF,
código IBGE e cultura quando o usuário clica em **Cadastrar / atualizar**.
Em seguida, chama `executar_cadastro(codigo, uf, cultura, database)`.

**Flow e task:** `dashboard/fluxo_cadastro.py` exige `PREFECT_API_URL`, converte
o caminho da base para texto e chama o flow diretamente:

```python
@flow(name="cadastrar-cidade-e-seguro", persist_result=False)
def fluxo_cadastro(codigo: int, uf: str, cultura: str, database: str) -> None:
    registrar_cidade(codigo, uf, cultura, database)
```

| Etapa | Entradas e origem | Saída e destino |
|---|---|---|
| Flow `fluxo_cadastro` | Código IBGE, UF, cultura selecionada e caminho SQLite recebidos do callback. | Retorna `None` após a task; erros são tratados pelo callback. |
| Task `registrar_cidade` | Mesmos parâmetros; consulta municípios já cadastrados e, se necessário, coordenadas via geobr. | Chama `registrar_seguro`; retorna `None`. |
| `registrar_seguro` | Município e cultura validados contra a base, além das coordenadas. | Grava `cadastro_municipios` e `seguros_simulados` no SQLite e exporta `carteira.csv` no mesmo diretório da base. |

Na configuração padrão, o SQLite fica em `data/calango.sqlite3` e a exportação
em `data/carteira.csv`; o Compose do painel monta `data` em `/app/data`.
Para uma combinação nova de cidade e cultura, são sorteados limites de
precipitação e temperatura e valor segurado. Repetir a combinação preserva
os valores existentes. Uma falha na exportação pode ocorrer **após** o
registro no SQLite; o usuário é informado e pode tentar novamente.

#### Task `registrar-cidade-e-seguro`

Implementação: `registrar_cidade` em `dashboard/fluxo_cadastro.py`. Ela é
chamada uma vez por `fluxo_cadastro`, sem `.submit()`; a task não configura
retries e usa `NO_CACHE` e `persist_result=False`. Trecho sem a docstring:

```python
@task(name="registrar-cidade-e-seguro", persist_result=False, cache_policy=NO_CACHE)
def registrar_cidade(codigo: int, uf: str, cultura: str, database: str) -> None:
    existente = next(
        (
            cidade
            for cidade in cadastrados(Path(database))
            if cidade.codigo_ibge == codigo
        ),
        None,
    )
    if existente is not None:
        latitude, longitude = existente.latitude, existente.longitude
    else:
        latitude, longitude = coordenadas_geobr(codigo, uf)
    registrar_seguro(codigo, uf, cultura, latitude, longitude, Path(database))
```

1. Recebe `codigo` inteiro do IBGE, `uf` e `cultura` em texto e `database`
   com o caminho do SQLite, encaminhados pelo flow.
2. `cadastrados` procura a cidade no banco. Se ela já existir, reutiliza suas
   coordenadas; caso contrário, `coordenadas_geobr` obtém um ponto
   representativo da malha municipal de 2020.
3. `registrar_seguro` valida cultura e coordenadas, grava a cidade e a
   apólice simulada e sincroniza o CSV. A task retorna `None`: seu resultado
   de negócio são as alterações persistidas, não um objeto retornado.
4. Erros de base, malha, validação ou exportação propagam para o flow; o
   callback do painel exibe falha em vez de indicar sucesso.

### 10.2 Relatório agroclimático

**Origem da chamada:** ao clicar em **Gerar relatório PDF**, o callback
`baixar_relatorio` em `dashboard/app.py` valida o recorte assinado, a seleção
de cidade e cultura cadastradas, a configuração da Groq e a URL do Prefect.
Ele adiciona a apólice ao recorte, prepara figuras Plotly e chama
`executar_fluxo(snapshot, figuras)`.

**Flow:** `dashboard/fluxo_relatorio.py` guarda temporariamente os dados em
memória sob um identificador aleatório. O flow recebe esse identificador e
encadeia as tasks de forma síncrona:

```python
@flow(name="gerar-relatorio-agroclimatico", persist_result=False)
def fluxo_relatorio(identificador: str) -> bytes:
    snapshot, figuras = recuperar_dados(identificador)
    analise = redigir_analise(snapshot["contexto"])
    return gerar_documento(snapshot, analise, figuras)
```

| Task | Entradas e origem | Saída e destino |
|---|---|---|
| `recuperar_dados` | Identificador recebido pelo flow; consulta o dicionário temporário no processo do painel. | Tupla `(snapshot, figuras)` para as próximas tasks. |
| `redigir_analise` | `snapshot["contexto"]`, com dados públicos do recorte climático e de produtividade. | Texto do agente `responder(..., origem="relatorio")`; a chamada usa a integração Groq configurada. |
| `gerar_documento` | Snapshot, texto da análise e figuras do painel. | Bytes do PDF renderizado por Chromium/Playwright. |

`executar_fluxo` remove o recorte da memória em `finally`, inclusive em caso
de erro; o callback entrega os bytes como `relatorio-calango-agro.pdf` ao
navegador. O flow e as tasks usam `persist_result=False`; as tasks também
usam `NO_CACHE`. Isso não impede que o Prefect registre metadados da execução.
O projeto não grava esse PDF no volume de snapshots climáticos.

#### Task `recuperar-dados-do-painel`

`recuperar_dados` recebe o identificador gerado por `executar_fluxo` e lê o
recorte do dicionário `_snapshots`, protegido pelo `_lock`. O armazenamento é
memória local do processo Dash, não uma tabela do Prefect nem arquivo.
Trecho de `dashboard/fluxo_relatorio.py`, sem a docstring:

```python
@task(name="recuperar-dados-do-painel", persist_result=False, cache_policy=NO_CACHE)
def recuperar_dados(identificador: str) -> tuple[dict, list[go.Figure]]:
    with _lock:
        return _snapshots[identificador]
```

A saída é a tupla `(snapshot, figuras)`: o flow passa
`snapshot["contexto"]` à próxima task e mantém o recorte e os gráficos para
o PDF. Um identificador ausente causa erro; ele não é substituído por dados
vazios. O `finally` em `executar_fluxo` remove o recorte ao terminar.

#### Task `redigir-analise-do-agente`

`redigir_analise` é chamada depois da recuperação e recebe apenas o
`contexto` do recorte. O código abaixo é de `dashboard/fluxo_relatorio.py`,
sem a docstring:

```python
@task(name="redigir-analise-do-agente", persist_result=False, cache_policy=NO_CACHE)
def redigir_analise(contexto: dict) -> str:
    return responder(INSTRUCAO, contexto, origem="relatorio")
```

`INSTRUCAO` pede análise em português com fontes e limitações, sem inventar
dados ou previsão municipal. `responder`, em `agente/chat.py`, fornece o
contexto selecionado ao agente LangChain/Groq; o rastreamento LangSmith é
opcional. A saída é uma string usada por `gerar_documento`, não um arquivo.
Configuração inválida, falha do serviço ou resposta vazia propagam erro e
impedem que o flow apresente o relatório como gerado.

#### Task `gerar-pdf`

`gerar_documento` recebe o snapshot completo, a análise textual e a lista de
figuras. O corpo da task delega a renderização a `dashboard/relatorio.py`;
trecho de `dashboard/fluxo_relatorio.py`, sem a docstring:

```python
@task(name="gerar-pdf", persist_result=False, cache_policy=NO_CACHE)
def gerar_documento(snapshot: dict, analise: str, figuras: list[go.Figure]) -> bytes:
    return gerar_pdf(snapshot, analise, figuras)
```

`gerar_pdf` monta o HTML e usa Chromium/Playwright para renderizar gráficos,
mapa e PDF. A saída são bytes devolvidos ao flow e enviados ao navegador pelo
callback. Falhas de renderização, carregamento do mapa ou navegador são
propagadas; não há PDF substituto de sucesso.

Para a descrição detalhada de como o contexto do Dash chega ao agente e como
o HTML, as tabelas e as figuras são impressos, consulte
[Geração do relatório PDF](relatorio_pdf.md).

### 10.3 Coleta climática por município

**Origem da chamada:** `deploy.py` registra `coleta-climatica-diaria` no work
pool `encontro-05`, com cron `0 6 * * *` e fuso `America/Sao_Paulo`. Após o
registro, um worker disponível executa o deployment no horário ou quando ele
é acionado manualmente. Os flows estão em `prefect/prefect-workers/flows/clima.py`.

**Entrada:** `referencia` opcional aceita data ou timestamp ISO; quando ausente,
usa a data atual em São Paulo. O flow lê as apólices da tabela
`seguros_simulados` no SQLite indicado por `CARTEIRA_DB`, em modo somente
leitura, e agrupa municípios por nome, rejeitando coordenadas conflitantes.
No Compose do worker, a base é `/opt/prefect/carteira/calango.sqlite3`, montada
de `data` em modo somente leitura. O CSV exportado não é a fonte dessa coleta.

**Trecho adaptado da submissão e da persistência** (as etapas intermediárias de
tratamento e montagem da coleta e a mensagem completa de erro foram omitidas):

```python
futures = [
    capturar_municipio.submit(municipality, reference)
    for municipality in municipalities
]
# O flow aguarda cada future e reúne resultados e falhas em collection.
salvar_coleta(collection)
if failure_rate_exceeded(len(failures), len(municipalities)):
    raise RuntimeError("Coleta interrompida: mais de 20% de municípios falharam.")
return collection
```

| Task | Entradas e origem | Saída e destino |
|---|---|---|
| `capturar_municipio` | Nome, latitude e longitude da carteira; data de referência. Consulta a API do projeto em `OPENMETEO_API_URL`, que acessa Open-Meteo, e a temperatura atual do OpenWeatherMap com `Secret.load("openweathermap-api-key")`. | Dicionário por município com temperaturas, divergência, flag de suspeita, chuva, histórico e previsão. A task tem duas novas tentativas com intervalo de 15 segundos. |
| `salvar_coleta` | Dicionário `collection` montado pelo flow com apólices, resultados, falhas, data e metadados. | Grava JSON versionado e `latest.json` na categoria `coletas`; retorna o caminho do arquivo versionado. |

As tasks de captura são submetidas com `.submit()` e seus futures são
resolvidos pelo flow. Uma diferença **maior que 3 °C** entre fontes marca o
município como suspeito. A coleta é salva mesmo com falhas parciais; acima
de 20% de municípios com falha, o flow termina em `Failed` depois de salvar.
Até 20%, retorna `collection`. A temperatura das fontes é atual, mesmo quando
se fornece uma data de referência histórica.

#### Task `capturar_municipio`

Implementação em `prefect/prefect-workers/flows/clima.py`. O flow submete uma
task para cada município único. Cada execução recebe um dicionário com
`municipio`, `latitude` e `longitude` e uma `reference_date` no formato
`AAAA-MM-DD`. Abaixo estão trechos do corpo, com etapas intermediárias
omitidas:

```python
@task(retries=2, retry_delay_seconds=15, log_prints=True)
def capturar_municipio(
    municipality: dict[str, Any],
    reference_date: str,
) -> dict[str, Any]:
    # Consulta a API climática do projeto com latitude, longitude e data.
    # ...
    api_key = Secret.load(SECRET_BLOCK_NAME).get()
    if not api_key:
        raise RuntimeError("O Secret Block OpenWeatherMap está vazio.")
    temperature_meteo = _finite_temperature(
        meteo.get("temperature_current_c"), "Open-Meteo"
    )
    temperature_openweather = _fetch_openweather_temperature(
        municipality["latitude"],
        municipality["longitude"],
        api_key,
    )
    suspicious = temperature_is_suspicious(temperature_meteo, temperature_openweather)
    # Monta e registra result com os valores obtidos.
    return result
```

1. A API climática do projeto recebe coordenadas e data e consulta o
   Open-Meteo; a task também busca a temperatura atual no OpenWeatherMap,
   usando o Secret Block `openweathermap-api-key`.
2. O dicionário retornado inclui `municipio`, temperaturas das duas fontes,
   `temperature_observed_date`, `temperature_difference_c`, `suspeito`,
   `rainfall_last_30d_mm`, `rainfall_next_7d_mm`, `daily_history` e
   `daily_forecast`. A chuva de 30 dias é parte do snapshot da API, mas não
   é o limite de seguro usado na decisão atual.
3. A própria task não grava snapshot. Seu future entrega o resultado ao flow.
   Em caso de falha há até duas novas tentativas com 15 segundos entre elas;
   se esgotadas, o flow registra município e erro em `failed_municipalities`.
   O valor do Secret não deve ser compartilhado em logs ou capturas.

#### Task `salvar_coleta`

Após reunir resultados e falhas, o flow chama a task com o dicionário
`collection`. Este trecho de `flows/clima.py` omite apenas a docstring:

```python
@task(log_prints=True)
def salvar_coleta(collection: dict[str, Any]) -> str:
    path = save_snapshot("coletas", collection["reference_date"], collection)
    get_run_logger().info("Snapshot de coleta salvo em %s", path)
    return str(path)
```

A entrada contém `reference_date`, `created_at`, `run_id`,
`total_municipalities`, `failed_count`, `municipalities`,
`failed_municipalities` e `policies`. `save_snapshot` grava os dois JSONs
descritos na seção 10.5; a task devolve o caminho do arquivo versionado, mas
o flow retorna o próprio `collection` quando a taxa de falhas é permitida.
Erro de gravação propaga para o flow. O salvamento acontece **antes** da
verificação do limite de 20%, inclusive para uma coleta parcial.

### 10.4 Processamento de indenizações simuladas

**Origem da chamada:** `deploy.py` também registra o deployment
`processar-indenizacoes`, sem agenda própria. A Automation configurada nesse
arquivo reage ao evento `prefect.flow-run.Completed` do flow de coleta e
chama o deployment de processamento. Ela passa o horário de início da run
como `referencia`; uma execução manual também pode fornecer data ou timestamp.

```python
reference = _reference_date(referencia)
collection = load_latest_snapshot("coletas", reference)
if failure_rate_exceeded(
    collection["failed_count"], collection["total_municipalities"]
):
    raise RuntimeError(
        f"Não é possível processar {reference}: a coleta teve mais de 20% "
        "de municípios com falha."
    )
return calcular_decisoes(collection)
```

| Etapa | Entradas e origem | Saída e destino |
|---|---|---|
| Flow `processar_indenizacoes` | `referencia`, normalizada para a data de São Paulo; lê `coletas/<data>/latest.json`. | Rejeita coleta ausente ou acima do limite de falhas; caso contrário, retorna o resultado da task. |
| Task `calcular_decisoes` | Coleta persistida, incluindo apólices, dados e falhas por município. | Executa `decide_policies`, grava snapshot em `indenizacoes` e retorna data, metadados, ID da coleta e listas `indemnities`, `alerts` e `manual_checks`. |

A decisão compara temperatura atual e chuva prevista em sete dias aos limites
da apólice. Casos críticos aparecem em `indemnities`, alertas em `alerts` e
dados faltantes, falhas, divergências ou temperatura de data diferente em
`manual_checks`. Os valores são simulações, não pagamentos. Os detalhes e
percentuais estão em [Seguro simulado](seguros_simulados.md).

#### Task `calcular_decisoes`

O flow chama essa task somente depois de ler e validar o snapshot de coleta.
Ela recebe o dicionário completo `collection`; a função de negócio
`decide_policies` combina as apólices e os resultados climáticos. Trechos
de `flows/clima.py`, omitindo docstring e laços de log por apólice:

```python
@task(log_prints=True)
def calcular_decisoes(collection: dict[str, Any]) -> dict[str, Any]:
    decisions = decide_policies(collection["policies"], collection)
    result = {
        "reference_date": collection["reference_date"],
        "created_at": datetime.now(ZoneInfo(TIME_ZONE)).isoformat(),
        "run_id": str(uuid4()),
        "collection_run_id": collection.get("run_id"),
        "decisions": decisions,
    }
    path = save_snapshot("indenizacoes", collection["reference_date"], result)
    # O código registra o caminho, as contagens e os itens das listas nos logs.
    return result
```

1. `decide_policies` associa cada apólice ao município e verifica falhas,
   suspeita de divergência, data da temperatura e validade dos dados.
2. Apólices críticas vão para `decisions["indemnities"]`, alertas para
   `decisions["alerts"]` e casos que precisam de revisão para
   `decisions["manual_checks"]`. Uma apólice normal não é adicionada a
   essas listas. Quando há classificação válida, o registro inclui o nível,
   fator e valor de indenização **simulado**.
3. `save_snapshot` grava `result` na categoria `indenizacoes` e a task retorna
   esse mesmo objeto ao flow. Falhas no cálculo ou na gravação propagam como
   erro; os logs podem conter informações da carteira e devem ser revisados
   antes de compartilhamento.

!!! warning "Data e concorrência"
    A Automation passa o **início da run**, não o parâmetro `referencia` da
    coleta. Se uma coleta manual usar data diferente, confira a data usada no
    processamento. O flow lê o `latest.json` da data, não um ID específico:
    outra coleta da mesma data, inclusive parcial, pode substituí-lo antes da
    leitura. Use ambiente isolado e evite coletas simultâneas da mesma data.

### 10.5 Onde os resultados ficam

O Prefect armazena estados, logs e metadados das runs; a persistência de
negócio do pipeline climático é feita pelo próprio código em
`prefect/prefect-workers/flows/storage.py`:

```text
CLIMATE_DATA_DIR/
├── coletas/AAAA-MM-DD/<run_id>.json
├── coletas/AAAA-MM-DD/latest.json
├── indenizacoes/AAAA-MM-DD/<run_id>.json
└── indenizacoes/AAAA-MM-DD/latest.json
```

No Compose dos workers, `CLIMATE_DATA_DIR=/opt/prefect/data`, associado ao
volume compartilhado `climate_data`. Cada gravação usa arquivo temporário e
substituição atômica para cada destino. O `run_id` no JSON é um UUID gerado
pelo código de negócio, não necessariamente o ID da flow run do Prefect.
O snapshot de decisões também guarda `collection_run_id`, que identifica o
snapshot de coleta usado. Fora do Compose, a raiz padrão é `data`, relativa
ao diretório de execução, salvo configuração de `CLIMATE_DATA_DIR`.

Consulte [Flows e dados](flows.md) para o resumo das regras e
[Código e docstrings](codigo.md) para as funções completas.

## 11. Roteiro de troubleshooting

1. **Deployment não inicia:** confira se o Server está saudável, se o worker
   está online e se ambos apontam ao mesmo `PREFECT_API_URL`.
2. **Run fica `Scheduled`/`Late`:** verifique schedule, work queue, worker e
   capacidade do pool.
3. **Run fica `Pending`:** confira o worker e a infraestrutura de execução.
4. **Task fica em `AwaitingRetry`:** leia a mensagem da task e confira retries,
   timeout e disponibilidade do serviço chamado.
5. **Flow fica `Failed`:** abra a mensagem/traceback do flow; um erro de task
   pode ter se propagado após esgotar retries.
6. **Flow fica `Crashed`:** investigue processo/container, memória, rede e
   logs do worker; isso pode ser infraestrutura, não exceção de negócio.
7. **Automation não dispara:** valide evento esperado, filtros do recurso,
   estado terminal e deployment alvo. Um flow `Failed` não corresponde a um
   gatilho `Completed`.
8. **Secret não carrega:** confira se o worker usa o mesmo Prefect Server e se
   o nome do Block document corresponde exatamente ao passado a `Secret.load`.
   Não resolva imprimindo o valor.

## 12. Referências oficiais

Documentação Prefect 3:

- [Flows](https://docs.prefect.io/v3/concepts/flows)
- [Tasks](https://docs.prefect.io/v3/concepts/tasks)
- [Task runners e concorrência](https://docs.prefect.io/v3/concepts/task-runners)
- [Estados](https://docs.prefect.io/v3/concepts/states)
- [Deployments](https://docs.prefect.io/v3/concepts/deployments)
- [Work pools](https://docs.prefect.io/v3/concepts/work-pools)
- [Workers](https://docs.prefect.io/v3/concepts/workers)
- [Blocks](https://docs.prefect.io/v3/concepts/blocks)
- [Automations](https://docs.prefect.io/v3/concepts/automations)
- [Logging](https://docs.prefect.io/v3/how-to-guides/workflows/add-logging)
- [Variables](https://docs.prefect.io/v3/how-to-guides/configuration/variables)
- [Referência da API Python](https://reference.prefect.io/)
