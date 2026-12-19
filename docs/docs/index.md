# Calango Agro: clima e produtividade

## Problema e solução

Fenômenos climáticos como o El Niño tornam as condições de chuva, temperatura
e umidade mais intensas e imprevisíveis em muitas regiões do Brasil. Diante
dessas mudanças climáticas, o produtor rural enfrenta perdas maiores, menos
tempo para decidir e dificuldade para entender a cobertura disponível para sua
propriedade. Essas informações também costumam estar dispersas entre fontes
meteorológicas, dados municipais e regras da apólice.

O Calango Agro é uma plataforma criada para aproximar o produtor rural dessas
informações. Com a seleção da cidade e da cultura, a solução organiza dados
climáticos em tempo real, previsões recentes e referências históricas em uma
interface única. Assim, o produtor pode acompanhar as condições climáticas que
afetam a lavoura e consultar de forma mais clara os indicadores associados à
cobertura do seu seguro agrícola.

Na implementação atual, o Calango Agro reúne um **painel local de análise
agroclimática**, um agente LangChain/Groq e uma infraestrutura de coleta
climática orquestrada pelo Prefect. O painel combina dados do Open-Meteo e do
OpenWeatherMap com referências históricas de clima e rendimento agrícola
estadual. O Prefect coordena os cadastros e a geração de relatórios e,
separadamente, os fluxos automatizados de coleta e processamento das apólices.

## Arquitetura da aplicação

O painel reúne informações para consulta do produtor. Em paralelo, os flows
Prefect fazem a coleta agendada e o processamento das apólices. O painel não
consome os snapshots do pipeline: são componentes relacionados ao domínio
agroclimático, mas com caminhos de dados separados.

```mermaid
flowchart LR
    Produtor["Produtor rural"] --> Painel["Painel Dash<br/>cidade e cultura"]
    Painel --> API["API FastAPI"]
    API --> Meteo["Open-Meteo<br/>condições e previsão"]
    Painel --> SQLite["SQLite<br/>cadastro e referências históricas"]
    Painel --> Geobr["geobr<br/>malha municipal"]
    Painel --> Chat["Agente conversacional<br/>LangChain + Groq"]
    Chat -. "rastreamento opcional" .-> LangSmith["LangSmith"]

    subgraph FlowsPainel["Flows Prefect acionados pelo painel"]
        Cadastro["Flow de cadastro<br/>cidade e seguro simulado"]
        Relatorio["Flow de relatório<br/>agente + PDF"]
    end
    Painel --> Cadastro
    Painel --> Relatorio
    Relatorio -. "análise do agente" .-> Chat
    Relatorio --> PDF["PDF devolvido ao navegador"]

    subgraph Orquestracao["Pipeline climático Prefect"]
        Server["Prefect Server + UI<br/>PostgreSQL"] --> Worker["Work pool e workers"]
        Worker --> Coleta["Flow de coleta"]
        Coleta --> Snapshot["Volume Docker<br/>snapshots JSON"]
        Snapshot --> Indemnizacao["Flow de processamento<br/>de apólices"]
        Server --> Automacao["Automation<br/>somente após Completed"]
        Automacao --> Indemnizacao
    end
    Cadastro -. "execução e metadados" .-> Server
    Relatorio -. "execução e metadados" .-> Server
    Coleta --> API
    Coleta --> OWM["OpenWeatherMap<br/>chave em Secret Block"]
    Indemnizacao --> Snapshot
```

## Pipelines do Prefect

O pipeline climático tem dois flows independentes. O primeiro coleta as
condições meteorológicas por município; o segundo calcula resultados para as
apólices usando a coleta persistida. O agendamento da coleta é diário às 06:00,
no fuso `America/Sao_Paulo`; o segundo flow é iniciado por uma Automation quando
a coleta termina em `Completed`, e também pode ser executado manualmente.

```mermaid
flowchart TD
    Schedule["Deployment: coleta diária<br/>06:00 - America/Sao_Paulo"] --> Coleta["Flow: coletar_dados_climaticos"]
    Manual["Execução manual"] --> Coleta
    Coleta --> Carteira["Carregar e validar carteira"]
    Carteira --> Unicos["Agrupar municípios<br/>e validar coordenadas"]
    Unicos --> Tasks["Tasks concorrentes<br/>capturar_municipio"]
    Tasks --> Consultas["Consultar as fontes meteorológicas"]
    Consultas --> Fonte1["API FastAPI / Open-Meteo"]
    Consultas --> Fonte2["OpenWeatherMap<br/>Secret Block"]
    Fonte1 --> Validar{"Consulta válida?"}
    Fonte2 --> Validar
    Validar -->|"Sim"| Resultado["Resultados, suspeitas<br/>e falhas por município"]
    Validar -->|"Não: até 2 retries<br/>com 15 s de intervalo"| Consultas
    Validar -->|"Falha após retries"| Resultado
    Resultado --> Persistir["Salvar snapshot JSON<br/>versionado e latest"]
    Persistir --> Limite{"Mais de 20%<br/>das cidades falharam?"}
    Limite -->|"Sim"| Falha["Flow Failed<br/>snapshot parcial preservado"]
    Limite -->|"Não"| Sucesso["Flow Completed"]
    Sucesso --> Evento["Automation reage<br/>somente a Completed"]
    Evento --> IndemFlow["Flow: processar_indenizacoes"]
    IndemFlow --> Ler["Ler snapshot da coleta"]
    Ler --> Decidir["Calcular indenizações simuladas,<br/>alertas e revisões manuais"]
    Decidir --> Salvar["Salvar snapshot de decisões"]
```

### Robustez e consistência

- **Falhas isoladas:** cada município é processado em sua task; uma falha local
  é registrada sem descartar automaticamente os resultados das demais cidades.
- **Retentativas:** tarefas de consulta podem ser repetidas pelo Prefect em
  falhas transitórias.
- **Limite de falhas:** acima de 20% de municípios com falha, o flow termina
  como `Failed`; como a Automation exige `Completed`, não inicia o processamento
  de apólices nesse caso.
- **Validação cruzada:** a temperatura é comparada entre fontes; divergências
  acima do limite configurado são encaminhadas para revisão, não para decisão
  automática.
- **Persistência auditável:** snapshots preservam resultados, falhas e versões
  por execução. A escrita atômica reduz o risco de deixar JSON incompleto.
- **Passagem desacoplada:** a Automation inicia o segundo deployment após o
  sucesso, e o flow de apólices lê os dados do volume compartilhado em vez de
  receber um payload grande.

### Vantagens do Prefect nesta solução

- Flows e tasks são definidos em Python e podem ser testados junto com as
  funções do projeto.
- O agendamento, os estados das execuções, os retries e os logs ficam
  centralizados na UI e na API do Prefect.
- Work pools e workers separam o serviço de orquestração da execução do código
  e permitem aumentar o número de workers conforme a carga.
- Automations conectam os dois flows por evento de estado, sem acoplá-los
  diretamente.
- PostgreSQL preserva os metadados do orquestrador entre reinicializações; o
  volume `climate_data` compartilha os snapshots entre workers.

Esses mecanismos melhoram a recuperação, a rastreabilidade e a operação do
pipeline, mas não garantem disponibilidade dos provedores externos nem
transformam os resultados em cobertura contratual. O seguro mostrado pelo
projeto é simulado; consulte [seus limites](seguros_simulados.md).

### Cadastro, agente e geração de relatórios

Além dos flows climáticos agendados, o painel executa flows Prefect sob demanda
para cadastrar cidade/seguro e gerar relatórios. O caminho do chat também usa o
agente, mas **não é um flow Prefect independente**: a conversa chama LangChain
e Groq diretamente; a geração de relatório, por sua vez, chama o agente como
uma task Prefect. O rastreamento das chamadas ao agente no LangSmith é opcional.

```mermaid
flowchart TD
    Usuario["Produtor no painel Dash"] --> Acao{"Ação"}

    Acao -->|"Cadastrar cidade e cultura"| Cadastro["Flow Prefect<br/>cadastrar-cidade-e-seguro"]
    Cadastro --> Registrar["Task registrar-cidade-e-seguro"]
    Registrar --> Geobr["Obter coordenadas<br/>quando necessário: geobr"]
    Geobr --> SQLite["Gravar cadastro e seguro<br/>simulado no SQLite"]
    Registrar --> SQLite

    Acao -->|"Perguntar no chat"| Pergunta["Pergunta + contexto selecionado<br/>e histórico validado"]
    Pergunta --> Modo{"Modo de conversa"}
    Modo -->|"Pergunta sobre clima e dados"| Agente["LangChain Agent<br/>responder"]
    Modo -->|"Consulta de seguro"| Simulacao["Cálculo local<br/>responder_seguro"]
    Agente --> Groq["Modelo Groq"]
    Agente -. "opcional" .-> LangSmith["Trace no LangSmith"]
    Groq --> Resposta["Resposta no painel"]
    Simulacao --> Resposta
    Simulacao -. "rastreamento opcional" .-> LangSmith

    Acao -->|"Gerar relatório PDF"| Validar["Validar recorte, cadastro<br/>e configurações"]
    Validar --> Snapshot["Guardar recorte e gráficos<br/>temporariamente na memória do painel"]
    Snapshot --> FlowPDF["Flow Prefect<br/>gerar-relatorio-agroclimatico"]
    FlowPDF --> Recuperar["Task recuperar-dados-do-painel"]
    Recuperar --> Analise["Task redigir-analise-do-agente"]
    Analise --> AgentePDF["LangChain Agent + Groq"]
    AgentePDF -. "rastreamento opcional" .-> LangSmith
    AgentePDF --> Gerar["Task gerar-pdf<br/>Playwright + Chromium"]
    Gerar --> Limpar["Remover recorte temporário<br/>mesmo se houver falha"]
    Limpar --> PDF["Bytes do PDF devolvidos<br/>ao navegador"]
```

O cadastro e o relatório são invocados diretamente pelo processo do painel; não
dependem de deployment ou worker, mas precisam do Prefect configurado para
registrar e acompanhar a execução. No relatório, os dados e gráficos ficam
temporariamente na memória do mesmo processo que executa o flow. O resultado
do PDF é devolvido ao navegador e não é persistido no volume de snapshots
climáticos. O `finally` remove os dados temporários mesmo quando ocorre erro.

O chat não possui retries ou estado de flow Prefect próprios. No modo de
perguntas sobre clima e dados, valida a pergunta e o histórico e envia o
contexto selecionado ao agente LangChain/Groq; no modo de seguro, calcula uma
simulação local a partir dos limites cadastrados. Erros de configuração ou do
provedor são apresentados ao usuário. Quando o rastreamento LangSmith está
habilitado, as chamadas ao agente podem ser inspecionadas separadamente das
execuções Prefect.

## O que está disponível

- Cadastro de municípios, seleção de cultura, indicadores, gráficos e mapas.
- Assistente para perguntas sobre o recorte selecionado e geração de relatório
  PDF mediante solicitação do usuário.
- API climática FastAPI e pipeline Prefect, com seus próprios
  snapshots e regras de análise de apólices.

O painel e o pipeline apresentam [simulações de seguro](seguros_simulados.md)
com limites gerados aleatoriamente. Não são contratos, decisões de pagamento,
laudos, diagnósticos agronômicos ou previsões municipais de produtividade.

## Por onde começar

1. [Guia do usuário](guia_do_usuario.md): instalação, cadastro e operação.
2. [Bibliotecas e ferramentas](bibliotecas.md): dependências e suas funções.
3. [Componentes e fluxo de dados](componentes.md): módulos, base e integrações.
4. [Bases climáticas e IBGE](bases_de_dados.md): procedência, transformação e importação.
5. [Código e docstrings](codigo.md): referência extraída do código-fonte.
6. [Arquitetura](arquitetura.md), [APIs](api.md) e [flows](flows.md): detalhes
   da infraestrutura compartilhada e do pipeline climático.
7. [Roteiro de testes operacionais](operacao_testes.md): saúde do Docker,
   concorrência, escala, resiliência e falhas em ambiente controlado.
8. [Testes](testes.md) e [evidências](evidencias.md): suíte e resultados observados.

Os registros incrementais de construção estão na pasta `docs` do projeto,
em arquivos numerados `.txt`. Resultados anteriores não substituem uma nova
execução dos testes.
