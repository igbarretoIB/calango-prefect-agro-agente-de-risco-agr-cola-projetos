# Guia do usuário

## 1. Pré-requisitos

- Docker Desktop em execução (Docker Engine e Compose v2).
- Uma chave ativa do OpenWeatherMap. A chave deve ser criada e guardada no
  Prefect UI, nunca em arquivo, variável de ambiente ou comando do repositório.
- Portas locais 4200, 8000 e 8001 disponíveis.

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

O mesmo Dockerfile inclui a API, o código dos flows e `carteira.csv`. O serviço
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
script também cria ou atualiza a Automation de sucesso.

## 6. Criar o Secret Block

Na UI do Prefect, abra **Blocks → Add Block → Secret → Create**:

| Campo | Valor |
|---|---|
| Block Name | `openweathermap-api-key` |
| Value | Sua chave do OpenWeatherMap |

Use o campo de senha e não compartilhe a chave em capturas, logs ou commits. A
chave pode levar algum tempo para ser ativada pelo provedor.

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
em [testes e evidências](testes.md). Não inclua a chave nas capturas.

## 11. Painel agroclimático local

Para executar em Docker, gere a base se necessário e inicie o Compose específico:

```powershell
uv sync
uv run task dataset
docker compose -f docker-compose.risco.yml up -d --build --wait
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

No painel, abra **Cadastrar ou atualizar município**, escolha UF e município e
cadastre-o. O geobr baixa a malha de 2020 e calcula um ponto representativo;
requer internet e não altera a carteira nem os municípios dos flows Prefect.
Os filtros usam apenas municípios cadastrados. Selecione uma cultura e consulte
o clima, os gráficos e o rendimento estadual histórico.

O mapa marca o centroide da malha municipal geobr de 2020, calculado em
projeção equivalente; ele pode ficar fora de municípios com formato irregular.
Uma linha vermelha indica o limite municipal simplificado; reduza o zoom para
ver o contorno completo. Não use essa linha para delimitar propriedades.
As coordenadas já cadastradas continuam sendo usadas nas consultas climáticas
e no PDF. A opção Satélite NASA usa o mosaico histórico Blue Marble de 2004,
com resolução de aproximadamente 500 m: não mostra a lavoura atual nem detalhes
urbanos. Também há um mapa de ruas OpenStreetMap. A malha e os mapas requerem
internet; a área visualizada é enviada ao provedor do mapa selecionado.
Use **Centralizar no município** para retornar ao centroide e ao zoom inicial
após mover ou ampliar o mapa. A ampliação não melhora a resolução do mosaico.

Para o agente, configure no `.env` local uma chave Groq válida usando
`GROQ_API_KEY` ou `GROQ_API`; opcionalmente defina `GROQ_MODEL`. Não compartilhe
a chave nem a inclua no Git. Ao enviar uma pergunta, o texto e o contexto
agregado selecionado são enviados à Groq: não inclua dados pessoais, de
apólices ou credenciais. A resposta precisa ser conferida.
O modelo padrão é `openai/gpt-oss-120b`. Se `GROQ_MODEL` estiver configurado
explicitamente, confira se o modelo está disponível para sua conta. A Groq
pode aplicar limites e custos conforme o plano contratado.

Para reiniciar a conversa, clique em **Limpar conversa**. As mensagens, o
histórico da aba, o rascunho e o aviso do chat são removidos; a seleção de
município e cultura permanece. A limpeza não apaga rastros já enviados ao
LangSmith ou dados mantidos por serviços externos.

### Rastreamento opcional no LangSmith

O rastreamento completo fica **desativado por padrão**. Para ativá-lo,
configure no `.env` local a chave em `LANGSMITH_API_KEY` ou `LANGSMITH_API` e acrescente:

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=calango-agro
```

O nome do projeto é opcional. Reinicie o painel para aplicar as variáveis; no
Compose, recrie o serviço `dashboard` após alterar o `.env`:

```powershell
docker compose -f docker-compose.risco.yml up -d --no-deps dashboard
```

Ao enviar uma pergunta ou gerar um relatório, a execução do agente, incluindo
pergunta, histórico, dados de contexto, chamadas de ferramenta, respostas e
erros, pode ser registrada no LangSmith. O painel informa o usuário sobre esse
envio antes da operação. Não inclua dados pessoais, de apólices nem segredos.
As execuções são identificadas por `chat` ou `relatorio` no projeto configurado.
Verifique no LangSmith se os rastros chegaram; a resposta do agente não
garante a entrega do rastreamento. Para desativar, use
`LANGSMITH_TRACING=false` e recrie o painel. Nunca compartilhe a chave.

A comparação usa médias municipais estaduais não ponderadas da climatologia
TerraClimate de 1975 a 2024 e o último dia completo fornecido pelo Open-Meteo.
Chuva mensal dividida pelos dias do mês é uma aproximação, não uma normal
diária medida. O rendimento é a média dos anos
com valor positivo disponíveis entre 2023 e 2025, não uma previsão municipal.
Os desvios são indicadores exploratórios, não diagnóstico agronômico nem
decisão de seguro.
