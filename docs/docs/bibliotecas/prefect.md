# Prefect

## O que é e para que serve

Prefect é uma plataforma de orquestração de fluxos Python. No projeto coordena
coleta e processamento climático e o fluxo de geração do relatório.

## Funcionalidades e APIs principais

`@flow` define um fluxo e `@task` identifica uma etapa observável; tarefas
podem ter tentativas e políticas de cache. Um servidor configurado registra
execuções; a existência do servidor não garante sucesso dos provedores.
As tarefas podem ser executadas com política de retry e timeout; a escolha
depende de a operação ser idempotente. Estados de execução distinguem sucesso,
falha, cancelamento e espera, permitindo diagnóstico sem confundir uma
execução iniciada com uma concluída.

| API | Para que serve |
|---|---|
| `@flow` | Define a unidade observável de orquestração. |
| `@task` | Define uma etapa, com estado, logs e política de repetição. |
| `task.fn(...)` | Executa o corpo Python diretamente, sem criar execução Prefect. |
| `task.submit(...)` | Agenda uma task no runner do flow e devolve um future. |
| `NO_CACHE` / `persist_result` | Controla reaproveitamento e persistência de resultados. |
| `get_run_logger()` | Vincula mensagens de log à execução corrente. |
| `Secret.load(...)` | Lê um Secret Block configurado no ambiente Prefect. |
| `flow.from_source(...).deploy(...)` | Registra um deployment em um work pool. |
| `CronSchedule(...)` | Define execuções periódicas. |
| `Automation` / `EventTrigger` / `RunDeployment` | Inicia um deployment em resposta a eventos Prefect. |

## Exemplo didático

```python
from prefect import flow, task

@task
def converter(valor: float) -> float:
    """Converte centímetros em milímetros."""
    return valor * 10

@flow
def exemplo() -> float:
    """Executa uma conversão ilustrativa."""
    return converter(2)

print(converter.fn(2))  # 20
```

`.fn` chama diretamente o corpo Python da tarefa, sem executá-la como tarefa
Prefect. Chamar `exemplo()` em vez disso executa o fluxo e pode acessar ou
iniciar serviços Prefect conforme a configuração local.

## No projeto

Trecho de `dashboard/fluxo_relatorio.py`:

```python
@task(name="redigir-analise-do-agente", persist_result=False, cache_policy=NO_CACHE)
def redigir_analise(contexto: dict) -> str:
    return responder(INSTRUCAO, contexto, origem="relatorio")

@flow(name="gerar-relatorio-agroclimatico", persist_result=False)
def fluxo_relatorio(identificador: str) -> bytes:
    snapshot, figuras = recuperar_dados(identificador)
    analise = redigir_analise(snapshot["contexto"])
    return gerar_documento(snapshot, analise, figuras)
```

Trecho real de `dashboard/fluxo_relatorio.py`: `@task` marca a etapa que
solicita uma análise ao agente; `@flow` ordena recuperação do recorte,
análise e criação do PDF. `NO_CACHE` e `persist_result=False` evitam
reutilização e persistência desses resultados; logs e serviços externos têm
políticas próprias.

Para testar apenas a transformação de uma tarefa, a função original pode ser
chamada por `.fn`, como no exemplo. Para testar o fluxo Prefect completo,
chame `exemplo()` e considere a configuração do servidor, persistência e
efeitos externos. Um teste unitário da função não valida a implantação.

## Deployment, agenda e Automation

Uma função Python decorada só se torna agendada depois de um deployment e de
um worker compatível. Trecho adaptado de `prefect/prefect-workers/deploy.py`:

```python
deployment_id = flow.from_source(
    source=str(Path(__file__).parent),
    entrypoint="flows/clima.py:coletar_dados_climaticos",
).deploy(
    name="coleta-climatica-diaria",
    work_pool_name="encontro-05",
    schedules=[
        CronSchedule(cron="0 6 * * *", timezone="America/Sao_Paulo")
    ],
)
```

`deploy` devolve um identificador UUID, não os dados da coleta. O worker
busca as execuções previstas no work pool e registra estado e logs.
`CronSchedule` aplica a agenda no timezone indicado.

O projeto também registra uma `Automation` que escuta
`prefect.flow-run.Completed` para o flow de coleta e dispara um deployment
de processamento com `RunDeployment`. Assim, uma coleta que falha não é
tratada como coleta concluída. A execução aparece no Prefect com estados
distintos para cada flow e task; uma task marcada como `Completed` ainda não
garante que uma fonte externa forneceu dados corretos.

## Concorrência com futures

Em flows de coleta, `.submit(...)` agenda trabalhos por município sem
bloquear a criação de cada tarefa:

```python
futures = [
    capturar_municipio.submit(municipio, referencia)
    for municipio in municipios
]
resultados = [future.result() for future in futures]
```

**Resultado:** cada future representa uma execução de task; `.result()` espera
o resultado e propaga a falha daquela execução. A concorrência depende do
task runner, limites do provedor e recursos do worker.

## Logs, retries, timeout e estado

`get_run_logger()` associa mensagens à execução corrente de flow/task.
`@task(retries=N, retry_delay_seconds=...)` repete falhas conforme política;
`timeout_seconds` limita duração. Retry deve ser usado para operações
transitórias e idempotentes: não o aplique cegamente a envios ou gravações
que podem duplicar efeitos. Estados como `Completed`, `Failed` e `Crashed`
descrevem a execução observada e devem ser inspecionados junto dos logs.

```python
from prefect import flow, get_run_logger, task

@task(retries=2, retry_delay_seconds=1, timeout_seconds=10)
def carregar():
    """Exemplo local de tarefa observável."""
    get_run_logger().info("Lendo fonte de demonstração.")
    return [2023, 2024, 2025]

@flow
def executar():
    """Executa a tarefa e devolve seus dados."""
    return carregar()

print(carregar.fn())
```

```text
[2023, 2024, 2025]
```

`.fn()` executa somente a função Python, portanto não cria run nem log
associado ao servidor Prefect. Para testar retries, estados e configuração de
worker, execute o flow em ambiente isolado; não confunda teste unitário com
execução orquestrada.

### Parâmetros, resultados e subflows

Funções decoradas podem receber argumentos normais do Python. Um flow pode
chamar tasks e outros flows; Prefect registra hierarquia e estados. `Future`
retornado por `.submit` permite concorrência, e `.result()` aguarda e relança
falhas. `return_state=True` permite obter o estado final sem converter uma
falha em resultado válido; inspecione o estado antes de usar seu valor.

No projeto, Prefect separa coleta climática, processamento e geração do
relatório. O deployment conecta o fluxo a um work pool e agenda; sem worker
ativo, criar a definição do deployment não executa a tarefa.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Prefect: visão de API

Orquestra flows, tasks, deployments e automações.

`@flow` é unidade observável; `@task` é etapa. `.submit()` cria future concorrente e `.fn()` executa sem orquestração. Retry deve ser idempotente.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 Os flows do relatório, cadastro e workers usam tasks, logs, retries e work pools.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `flow` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `task` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_run_logger` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Future` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `State` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `NO_CACHE` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `CronSchedule` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Deployment` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `flow.deploy` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `flow.from_source` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Automation` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `EventTrigger` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RunDeployment` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `task.submit` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `retries` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `timeout_seconds` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from prefect import flow,task
@task
def double(v): return v*2
@flow
def example(v): return double(v)
print(double.fn(3))

```

Saída esperada:

```text
6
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

print(version("prefect"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
