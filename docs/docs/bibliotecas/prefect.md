# Prefect

## O que é e para que serve

Prefect é uma plataforma de orquestração de fluxos Python. No projeto coordena
coleta e processamento climático e o fluxo de geração do relatório.

## Funcionalidades

`@flow` define um fluxo e `@task` identifica uma etapa observável; tarefas
podem ter tentativas e políticas de cache. Um servidor configurado registra
execuções; a existência do servidor não garante sucesso dos provedores.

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
def redigir_analise(snapshot: dict) -> str:
```

É apenas a assinatura da etapa: ela chama a Groq. `NO_CACHE` e
`persist_result=False` evitam reutilização e persistência de resultados dessa
tarefa; logs e serviços externos têm políticas próprias.
