# Arquitetura

```mermaid
flowchart LR
    UI["Prefect UI / API"] --> Server["Prefect Server 3.7.6"]
    Server --> Postgres["PostgreSQL 16"]
    Server --> Pool["Work pool process"]
    Pool --> Workers["Workers Prefect"]
    Workers --> API["API FastAPI Open-Meteo"]
    API --> Meteo["Open-Meteo"]
    Workers --> Weather["OpenWeatherMap"]
    Workers --> Secret["Secret Block"]
    Workers --> Volume["Volume climate_data"]
    Volume --> Indemnity["Flow de indenização"]
    Server --> Automation["Automation: coleta Completed"]
    Automation --> Indemnity
    Docs["MkDocs"] --> Browser["Navegador"]
    Browser --> Dashboard["Painel Dash local"]
    Dashboard --> API
    Dashboard --> DB["SQLite: clima, produtividade e cadastro"]
    Dashboard --> Geo["geobr: malha municipal"]
    Dashboard --> Agent["LangChain + Groq"]
```

## Componentes

| Componente | Responsabilidade |
|---|---|
| Prefect server + PostgreSQL | UI, API de orquestração, agenda, estados e metadados |
| Work pool `encontro-05` | Distribui as runs aos workers |
| `prefect-worker` | Executa as tasks e os dois flows; escalável no Compose |
| API FastAPI | Consulta Open-Meteo e entrega métricas diárias validadas |
| OpenWeatherMap | Fonte independente para temperatura atual |
| Secret Block | Guarda a API key sem registrá-la em código |
| Volume `climate_data` | Armazena histórico JSON compartilhado entre workers |
| MkDocs Material | Serve documentação em `http://localhost:8001` |
| Painel Dash | Filtros, mapas e indicadores exploratórios; usa a API local diretamente |
| SQLite | Dados analíticos locais e cadastro de municípios, separado da carteira |
| geobr | Obtém malha municipal e ponto representativo para o cadastro |
| LangChain + Groq | Responde perguntas com o contexto selecionado, mediante envio pelo usuário |

## Fluxo de execução

1. O deployment diário inicia a coleta às 06:00 no fuso de São Paulo.
2. A carteira é validada e agrupada por município; cada coordenada recebe uma
   task concorrente do Prefect.
3. A task consulta a API Open-Meteo (chuva diária e temperatura atual) e o
   OpenWeatherMap (temperatura atual).
4. O resultado, suspeitas e falhas são persistidos sob a data de referência.
5. Se a coleta completa com até 20% de falhas, o flow termina `Completed`; a
   Automation inicia o deployment independente de indenização.
6. O segundo flow lê o snapshot compartilhado e salva as decisões por apólice.
   Suspeitas/falhas ficam em revisão manual; não recebem indenização nem alerta.

O segundo flow não recebe um retorno volumoso da coleta e não é chamado por
ela. A Automation apenas inicia o deployment; dados completos ficam no volume.

O painel não lê os snapshots nem altera a carteira dos flows. Ele consulta a
API meteorológica diretamente para o município cadastrado e usa o SQLite para
as referências climatológicas e de produtividade.
