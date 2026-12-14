# Implementação passo a passo

Este registro descreve a adaptação do material preexistente para a Atividade
03. Os passos de configuração da UI dependem da execução no ambiente local.

## Passo 1 — requisitos e inventário

O PDF pede duas fontes (Open-Meteo e OpenWeatherMap), paralelismo do Prefect,
isolamento de falhas, limite de 20%, flows desacoplados, auditoria por data,
Secret Block, agenda no fuso de São Paulo e Automation. O projeto já continha
`carteira.csv`, Compose do server/workers e imagem Prefect 3.7.6; os Markdown e
a API antigos eram de um Guess Game e o Dockerfile de documentação era de um
dashboard ShopBrasil.

**Decisão:** preservar a base Prefect e carteira; adaptar a imagem do worker;
substituir a documentação alheia por conteúdo da Calango Agro; criar a API
Open-Meteo e os testes necessários.

## Passo 2 — API Open-Meteo

Foi criada a API FastAPI com `/health` e `/v1/weather`. A rota consulta chuva
diária e temperatura atual; separa explicitamente 30 datas anteriores e os
sete dias da previsão. Séries incompletas ou valores inválidos falham de forma
explícita, evitando transformar ausência de dados em zero milímetros.

**Verificação reproduzível:** iniciar `openmeteo-api`, consultar `/health` e
`/v1/weather`, e executar os testes automatizados listados em
[testes e evidências](testes.md).

## Passo 3 — coleta e decisões

O flow foi substituído por uma coleta de municípios agrupados da carteira,
com task `.submit()` concorrente, retry, comparação entre fornecedores e
registro por município. O flow de indenização é separado e aplica as regras
exatas do enunciado. Somente execução `Completed` deve iniciar a Automation.

**Verificação reproduzível:** testes unitários de agrupamento, fronteira de
20%, suspeita, indenização, alerta e revisão manual; no ambiente Docker,
observar tasks independentes na UI.

## Passo 4 — persistência e Docker

O volume nomeado `climate_data` é compartilhado entre workers. Cada execução
ganha um arquivo JSON versionado e um ponteiro do último resultado da data.
O Compose dos workers agora inclui a API, o site MkDocs e o volume; o Compose
original do server/PostgreSQL continua separado.

**Verificação reproduzível:** `docker compose config --quiet`, build das
imagens, `docker compose ps`, endpoint de saúde da API e build do MkDocs.

## Passo 5 — configuração do Prefect

Registrar os deployments dentro da imagem com `python deploy.py`; o script
também cria/atualiza a Automation com gatilho Flow run state `Completed` para
`coletar-dados-climaticos` e passa somente o horário/data de referência.
Criar o Secret Block `openweathermap-api-key` e conferir a Automation na UI. O
deployment de indenização não tem cron.

**Verificação operacional:** após a primeira credencial ser rejeitada com
HTTP 401, a chave atualizada foi transferida do `.env` local ao Secret Block,
sem expor o valor; a linha foi removida do `.env`. A nova chave passou na
consulta de teste. A coleta real processou os 20 municípios sem falhas e
terminou `Completed`; a Automation iniciou e concluiu o flow de indenizações.
Das 40 apólices, 12 receberam indenização (R$ 325.050,00), sem alertas ou
revisões manuais. As capturas reais de runs, tasks, Automation, work pool,
agendamento e Secret Block mascarado estão em `evidencias.pdf`; a chave não é
exibida.

## Passo 6 — documentação e relatórios

MkDocs reúne o guia, API, arquitetura, flows, testes e este registro. O
README apresenta a execução a partir da raiz. O relatório e o guia PDF são
gerados com `pdf/generate_report_pdf.py`; os comandos finais ficam no README.
O PDF de evidências também registra os comandos usados e as saídas verificadas
para testes unitários, Docker Compose, API, Prefect, snapshots e escala dos
workers.

## Critérios de conclusão

- [x] Testes unitários concluídos (12 casos).
- [x] Os dois Compose validados; imagens de API/worker e MkDocs construídas.
- [x] API acessível; consulta real retornou 30 dias históricos e 7 previstos.
- [x] Server e PostgreSQL saudáveis; work pool disponível.
- [x] Escala do Compose verificada com quatro e dois workers; escala normal
      restaurada para três workers.
- [x] Deployments e Automation registrados; gatilho, ação e destino conferidos
      via API Prefect.
- [x] Secret Block OpenWeatherMap cadastrado sem expor o valor.
- [x] Execução ponta a ponta: coleta e indenizações concluídas após atualizar
      a chave.
- [x] Snapshots reais de coleta e decisões conferidos no volume Docker.
- [x] Capturas reais da UI, resultados de terminal e `evidencias.pdf` reunidos
      sem revelar credenciais.
- [x] Cenários de falha de 20% e 40% comprovados por testes com mocks; não foi
      alterada a chave ativa para forçar falha do provedor.
- [x] Flows controlados registram município suspeito/falho; 25% de falhas
      encerram a coleta em `Failed`; alertas e revisões manuais foram conferidos.
- [x] PDFs de relatório/guia e site MkDocs gerados.
