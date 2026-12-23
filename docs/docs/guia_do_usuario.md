# Guia do usuário

Este guia apresenta o pipeline climático e o painel. Para verificar serviços,
executar testes automatizados e avaliar concorrência, escala e falhas em
ambiente controlado, consulte o [roteiro operacional](operacao_testes.md).
Os comandos que criam, escalam ou interrompem serviços devem ser executados
apenas em ambiente próprio ou com autorização.

Para conhecer visualmente fluxos, execuções, deployments, workers e demais
componentes do Prefect, consulte o [guia ilustrado do Prefect](guia_prefect.md).

## 1. Pré-requisitos

- Docker Desktop em execução (Docker Engine e Compose v2).
- Python 3.12 e `uv` para gerar a base e executar testes locais.
- Para o pipeline climático, uma chave ativa do OpenWeatherMap guardada no
  Secret Block do Prefect, nunca em arquivo ou comando do repositório.
  Essa chave não é necessária para consultar o clima no painel.
- Portas locais 4200, 8000, 8001 e 8051 ou 8052 disponíveis, conforme o modo
  isolado (`8051`) ou completo (`8052`) escolhido.

Para criar e configurar suas próprias credenciais em um novo ambiente, veja
[Chaves de API](chaves_api.md): Groq para chat climático e relatório,
LangSmith opcional para rastreamento e OpenWeatherMap para o pipeline Prefect.

## 2. Iniciar o Prefect server e PostgreSQL

No PowerShell, a partir da raiz do projeto:

```powershell
if (-not (Test-Path prefect\prefect-scheduler\.env)) {
    Copy-Item prefect\prefect-scheduler\.env.example prefect\prefect-scheduler\.env
}
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml up -d
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml ps
```

Espere o serviço `prefect-server` ficar saudável. Abra
[http://localhost:4200](http://localhost:4200). O serviço de inicialização cria
o work pool `encontro-05`.

O Compose usa o `.env` da pasta `prefect\prefect-scheduler`. Preserve um arquivo
local que já esteja configurado e não o envie ao Git. A cópia
`.env.example` documenta os nomes esperados.

## 3. Construir a API e a imagem do worker

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build
```

O mesmo Dockerfile inclui a API, o código dos flows e as regras de risco. O serviço
`openmeteo-api` executa a API; o worker utiliza a rede interna do Compose para
consultá-la. O código dos flows fica dentro da imagem, seguindo o laboratório.

## 4. Iniciar API, documentação e workers

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --scale prefect-worker=3
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
```

- Prefect UI: [http://localhost:4200](http://localhost:4200)
- Open-Meteo API e Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)
- MkDocs: [http://localhost:8001](http://localhost:8001)

Teste a API sem depender de uma chave OpenWeatherMap:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod "http://localhost:8000/v1/weather?latitude=-19.92&longitude=-43.94"
```

O segundo comando acessa a API pública do Open-Meteo. Ele retorna a temperatura
atual, chuva histórica, previsão e séries diárias usadas para auditoria.

## 5. Registrar os deployments

Execute o registro após o work pool estar disponível:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm prefect-worker python deploy.py
```

O deployment `coleta-climatica-diaria` tem agenda diária às 06:00 em
`America/Sao_Paulo`. O deployment `processar-indenizacoes` não tem agenda. O
script também cria ou atualiza a Automation de sucesso. O registro altera o
servidor Prefect e pode ativar execuções programadas: faça isso apenas no
ambiente autorizado. Ele pode sobrescrever deployments e Automation existentes.

## 6. Criar o Secret Block

Na UI do Prefect, abra **Blocks → Add Block → Secret → Create**:

| Campo | Valor |
|---|---|
| Block Name | `openweathermap-api-key` |
| Value | Sua chave do OpenWeatherMap |

Use o campo de senha e não compartilhe a chave em capturas, logs ou commits. A
chave pode levar algum tempo para ser ativada pelo provedor. Veja como criar
uma chave própria no [guia do OpenWeatherMap](api.md#criar-e-configurar-uma-chave-openweathermap).

## 7. Conferir a Automation de indenização

O `deploy.py` registra a Automation
`Processar indenizações após coleta concluída`. Na UI, abra **Automations** e
confira:

1. **Trigger:** **Flow run state**; flow
   `coletar-dados-climaticos`; estado **Completed**.
2. **Action:** **Run a deployment**; escolha
   `processar-indenizacoes` → `processar-indenizacoes`.
3. O parâmetro `referencia` recebe o horário de início da coleta e é
   normalizado para a data local.

Não selecione `All run states`: somente `Completed` deve iniciar a indenização.
As execuções trocam apenas essa referência curta; o flow de indenização lê o
snapshot persistido no volume compartilhado. O deployment de indenização não
tem agendamento próprio.

## 8. Executar e acompanhar

Use um ambiente isolado e dados sintéticos para testes. A execução real pode
consultar provedores, gravar snapshots e disparar o processamento de apólices.

Use **Deployments → coleta-climatica-diaria → Run** para uma execução de teste.
Na página da run, confira:

- tasks `capturar_municipio` criadas para cada município único e executadas em
  paralelo;
- avisos de município suspeito e erros de coleta, sem URLs com a chave;
- status `Completed` quando a taxa de falhas for até 20%;
- uma segunda run de indenizações iniciada pela Automation;
- listas de indenizações, alertas e conferências manuais nos logs.

Uma chave inválida faz as tasks falharem sem revelar a URL de consulta. Se mais
de 20% dos municípios falharem, a coleta termina em `Failed`, guarda o snapshot
parcial e não deve disparar a Automation.

## 9. Consultar os resultados e encerrar

Snapshots JSON versionados ficam no volume Docker `climate_data`, em
`/opt/prefect/data/coletas/<AAAA-MM-DD>/` e
`/opt/prefect/data/indenizacoes/<AAAA-MM-DD>/`. `latest.json` aponta para a
execução mais recente do dia; os outros arquivos preservam versões anteriores.

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml logs --tail 100
```

Para encerrar serviços, somente em ambiente próprio ou com autorização:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml down
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml down
```

`down` preserva os volumes. **Não use `down -v`** se quiser manter os snapshots
ou o banco de metadados do Prefect.

## 10. Evidências para entrega

Antes de entregar, capture no próprio ambiente: server e workers online; work
pool; Secret Block com valor mascarado; agenda e timezone; coleta paralela com
logs de suspeitas/falhas; Automation e run de indenização; execução inválida
sem disparo; e o snapshot persistido. O roteiro e a lista de verificação estão
no [roteiro operacional](operacao_testes.md). Não inclua a chave nas capturas.

## 11. Painel agroclimático local

Para executar em Docker, gere a base se necessário e inicie o Compose específico:

```powershell
uv sync
uv run task dataset
$env:COMPOSE_BAKE=0
docker compose -f docker-compose.risco.yml build api
docker compose -f docker-compose.risco.yml build dashboard
docker compose -f docker-compose.risco.yml up -d --wait
```

Acesse [http://127.0.0.1:8051](http://127.0.0.1:8051). O painel tem uma API
climática própria, separada dos containers anteriores. Em caso de erro no
build do Docker Desktop no Windows, consulte a [página Docker](docker.md).

Como alternativa sem Docker, na raiz do projeto, com Python 3.12 e `uv`:

```powershell
uv sync
uv run task dataset
uv run task api
```

Em outro terminal, execute `uv run task dashboard` e acesse
[http://localhost:8050](http://localhost:8050). Se o container da API já
estiver ativo na porta 8000, não inicie outra API; reconstrua sua imagem para
usar os novos campos. O painel local não possui autenticação e deve permanecer
em `127.0.0.1`.

### Exemplos das telas

As capturas a seguir mostram a aplicação com uma base isolada e **dados
fictícios**: cidade, coordenadas, clima, rendimento e valores de seguro são
apenas exemplos. O mapa de ruas usa OpenStreetMap na coordenada fictícia e
não representa a localização de um município chamado Cidade Exemplo. As datas
das imagens não são previsões atuais.

### Cadastrar município e cultura

1. Abra **Cadastrar ou atualizar município**.
2. Selecione a UF, o município e a cultura IBGE.
3. Clique em **Cadastrar / atualizar** e aguarde a mensagem de conclusão.
4. Para registrar outra cultura na mesma cidade, selecione-a e repita o cadastro.

![Formulário de cadastro com UF, município e cultura de exemplo](assets/guia/02-cadastro.png)

O fluxo Prefect consulta a malha geobr de 2020 e gera um registro de seguro
simulado. Cada cultura tem limites independentes. O cadastro exige o servidor
Prefect e pode precisar de internet para a malha. Consulte
[Seguro simulado](seguros_simulados.md) antes de migrar a carteira.

### Selecionar e atualizar a análise

1. Em **Selecionar análise**, escolha a UF, o município cadastrado e a cultura.
2. Aguarde o carregamento ou clique em **Atualizar clima** para consultar novamente.
3. Confira se o título do resumo corresponde à cidade e à cultura desejadas.

![Filtros de UF, município e cultura e botão Atualizar clima](assets/guia/01-filtros.png)

Os filtros de município usam apenas cidades cadastradas. A lista de culturas
contém as opções IBGE da UF; é necessário cadastrar a combinação específica
para habilitar o chat e o relatório. Sem a seleção cadastrada, a ação fica
desabilitada e uma mensagem orienta o usuário:

![Botão de relatório desabilitado enquanto falta uma seleção cadastrada](assets/guia/15-relatorio-desabilitado.png)

### Consultar clima e indicadores

Os cartões mostram a condição atual e a previsão para hoje e os próximos
dias. Confira data, temperatura, vento, umidade e chuva prevista:

![Cartões de clima atual e previsão para sete dias](assets/guia/03-previsao.png)

O resumo reúne temperatura e vento atuais, chuva prevista em sete dias e
rendimento estadual histórico. Esse rendimento não é previsão municipal.

![Resumo climático e de rendimento da cidade e cultura selecionadas](assets/guia/04-resumo.png)

Em **Indicadores de desvio**, compare o último dia completo com as referências
históricas estaduais. A média diária de chuva é uma aproximação calculada a
partir da média mensal, não uma normal diária observada.

![Indicadores de desvio de temperatura e precipitação](assets/guia/05-desvios.png)

Os **Alertas de risco simulados** aparecem logo abaixo. Veja os limites e o
status do resumo e, na tabela, a classificação da temperatura máxima e da
chuva previstas para cada dia. O resumo usa temperatura atual e chuva prevista
acumulada de sete dias; por isso, pode diferir de um alerta diário.

![Resumo de risco simulado e tabela de alertas diários](assets/guia/06-alertas.png)

Os limites e as indenizações são simulados e não representam contrato ou
pagamento. Se houver dados indisponíveis, leia o aviso e consulte os logs; não
interprete a ausência como chuva ou temperatura zero.

### Explorar mapa e gráficos

No mapa, escolha **Mapa** ou **Satélite NASA**. Use **Centralizar no município**
para retornar ao centroide e ao zoom inicial após mover ou ampliar a imagem.

![Mapa de ruas com marcador, seletor de camada e botão de centralização](assets/guia/07-mapa.png)

O marcador representa o centroide da malha municipal geobr de 2020, calculado
em projeção equivalente; ele pode ficar fora de municípios com formato
irregular. Uma linha vermelha indica o limite municipal simplificado; reduza
o zoom para ver o contorno. Não use essa linha para delimitar propriedades.
As coordenadas já cadastradas continuam sendo usadas nas consultas climáticas
e no PDF. O Satélite NASA usa o mosaico histórico Blue Marble de 2004, com
resolução de aproximadamente 500 m: não mostra a lavoura atual nem detalhes
urbanos. A ampliação não melhora essa resolução. A malha e os mapas requerem
internet; a área visualizada é enviada ao provedor do mapa selecionado.

O gráfico de clima compara chuva e temperatura no histórico recente e na
previsão. Passe o cursor sobre as séries para consultar os valores.

![Gráfico comparando chuva e temperatura histórica e prevista](assets/guia/08-temperatura-e-chuva.png)

O gráfico de vento apresenta as velocidades máximas diárias históricas e
previstas; o de rendimento compara os anos disponíveis para a cultura na UF.

![Gráfico de vento máximo diário histórico e previsto](assets/guia/09-vento.png)

![Gráfico do rendimento estadual anual da cultura selecionada](assets/guia/10-rendimento.png)

As tabelas abaixo dos gráficos detalham a previsão diária e o rendimento
estadual por ano. Confira as fontes e limitações indicadas na própria tela.

![Tabela de previsão diária de chuva, temperatura e vento](assets/guia/13-tabela-previsao.png)

![Tabela de rendimento estadual por ano](assets/guia/14-tabela-rendimento.png)

### Conversar com o agente

1. Selecione uma cidade e cultura cadastradas.
2. Escolha **Seguro simulado (local)** para consultar limites, status e
   indenização sem enviar dados da apólice à Groq.
3. Digite a pergunta e clique em **Enviar**. Para outro município ou cultura,
   altere os filtros; a conversa é reiniciada.
4. Use **Limpar conversa** para apagar as mensagens da aba.

![Chat local com uma pergunta e resposta sobre o seguro simulado](assets/guia/12-chat.png)

Se não existir seguro para a combinação selecionada, o painel informa que não
há dados e desabilita o chat e o relatório. Para usar o modo **Clima e
produtividade**, configure no `.env` local uma chave Groq válida usando
`GROQ_API_KEY` ou `GROQ_API`; opcionalmente defina `GROQ_MODEL`. Não compartilhe
a chave nem a inclua no Git. Ao enviar uma pergunta, o texto e o contexto
agregado selecionado são enviados à Groq: não inclua dados pessoais, de
apólices ou credenciais. A resposta precisa ser conferida.
O modelo padrão é `openai/gpt-oss-120b`. Se `GROQ_MODEL` estiver configurado
explicitamente, confira se o modelo está disponível para sua conta. A Groq
pode aplicar limites e custos conforme o plano contratado.
Veja [como criar a chave Groq](bibliotecas/groq.md#criar-uma-chave-de-api-groq).

Para reiniciar a conversa, clique em **Limpar conversa**. As mensagens, o
histórico da aba, o rascunho e o aviso do chat são removidos; a seleção de
município e cultura permanece. A limpeza não apaga rastros já enviados ao
LangSmith ou dados mantidos por serviços externos.

### Gerar relatório

![Seção Relatório técnico com o botão Gerar relatório PDF](assets/guia/11-relatorio.png)

1. Deixe carregados os dados do município e da cultura desejados.
2. Confirme que a chave Groq e `PREFECT_API_URL` estão configuradas e que o
   Prefect está acessível. O Chromium já é instalado na imagem do painel.
3. Clique em **Gerar relatório PDF** e aguarde o download.
4. Abra o arquivo e revise a análise, as tabelas, os gráficos, as fontes e
   limitações. O PDF inclui os limites, o resumo e a tabela diária dos alertas
   de risco simulados, além da indenização simulada. Esses dados de seguro são
   adicionados localmente e não são enviados à Groq. O relatório usa o mapa de
   ruas, mesmo que o satélite esteja selecionado na tela.
5. Se ocorrer erro, leia o aviso, verifique Prefect, Groq, rede e logs, e tente
   novamente depois de corrigir a causa. Não compartilhe credenciais nos logs.

### Rastreamento opcional no LangSmith

O rastreamento completo fica **desativado por padrão**. Para ativá-lo,
configure no `.env` local a chave em `LANGSMITH_API_KEY` ou `LANGSMITH_API` e acrescente:

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_AGENT_ID=calango-agro
LANGSMITH_AGENT_ENVIRONMENT=local
```

O agente `calango-agro` deve estar previamente cadastrado no workspace correto
do LangSmith, com ambiente `local`. O identificador é diferente do nome de
exibição. O Compose usa os valores acima como padrão para endpoint e destino;
na execução local, defina-os explicitamente. Se ambos os valores de agente
forem omitidos na execução local, o projeto `LANGSMITH_PROJECT` é usado como
destino alternativo. Reinicie o painel para aplicar as variáveis; no
Compose, recrie o serviço `dashboard` após alterar o `.env`:

```powershell
docker compose -f docker-compose.risco.yml up -d --no-deps dashboard
```

Evite configurar variáveis de projeto junto ao destino de agente. O
[diagnóstico local](bibliotecas/langsmith.md#variaveis-e-diagnostico-de-destino)
mostra como verificar conflitos sem revelar chaves.

Ao enviar uma pergunta ou gerar um relatório, a execução do agente, incluindo
pergunta, histórico, dados de contexto, chamadas de ferramenta, respostas e
erros, pode ser registrada no LangSmith. O painel informa o usuário sobre esse
envio antes da operação. Não inclua dados pessoais, de apólices nem segredos.
As execuções são identificadas por `chat` ou `relatorio` no destino configurado.
O seguro simulado também registra pergunta, histórico e resposta, incluindo
valores simulados; use somente dados fictícios, sem credenciais. A criação do
PDF gera um trace operacional separado, sem o conteúdo do documento.
Veja [os nomes e limites dos traces](bibliotecas/langsmith.md#traces-dos-tres-caminhos).
Verifique no LangSmith se os rastros chegaram; a resposta do agente não
garante a entrega do rastreamento. Para desativar, use
`LANGSMITH_TRACING=false` e recrie o painel. Nunca compartilhe a chave.
Veja [como criar a chave LangSmith](bibliotecas/langsmith.md#criar-uma-chave-de-api-langsmith).

A comparação usa médias municipais estaduais não ponderadas da climatologia
TerraClimate de 1975 a 2024 e o último dia completo fornecido pelo Open-Meteo.
Chuva mensal dividida pelos dias do mês é uma aproximação, não uma normal
diária medida. O rendimento é a média dos anos
com valor positivo disponíveis entre 2023 e 2025, não uma previsão municipal.
Os desvios são indicadores exploratórios, não diagnóstico agronômico nem
decisão de seguro.
