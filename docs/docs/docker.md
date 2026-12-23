# Docker e Docker Compose

Esta página explica os conceitos de Docker e Docker Compose e como eles são
aplicados no pipeline Calango Agro. Os comandos foram escritos para serem
executados no PowerShell, a partir da raiz do repositório.

## Docker

Docker é uma plataforma para empacotar e executar aplicações em containers.
Uma **imagem** reúne o sistema base, as dependências e os arquivos necessários;
um **container** é uma instância executável dessa imagem. Containers isolam
processos e dependências, mas podem compartilhar redes e volumes.

O **Docker Engine** recebe comandos do cliente Docker, constrói imagens e
gerencia containers, redes e volumes. No Docker Desktop para Windows, estes
containers Linux são executados em um ambiente Linux gerenciado pelo Desktop.
Uma imagem é um modelo imutável; cada container adiciona uma camada gravável
temporária. Apagar o container não apaga automaticamente volumes ou diretórios
do host montados nele.

Um **Dockerfile** é a receita de build; `.dockerignore` limita o que pode
entrar no contexto enviado ao build. Uma **tag** identifica uma imagem, mas
pode passar a apontar para outra imagem após uma reconstrução.

No projeto, as imagens são construídas a partir de Dockerfiles. O Dockerfile
de `calango-agro-worker:local` prevê a API FastAPI, os flows Prefect, os testes
e as regras de risco. A carteira é fornecida em tempo de execução. A imagem
de documentação instala MkDocs Material e contém o site. O Prefect Server e o
PostgreSQL usam imagens oficiais.

### Dockerfile do worker

O arquivo `prefect/prefect-workers/Dockerfile.worker`:

1. parte da imagem oficial `prefecthq/prefect:3.7.6-python3.12`, mantendo a
   versão do servidor e dos workers alinhada;
2. define `/opt/prefect` como diretório de trabalho;
3. instala as dependências listadas em
   `prefect/prefect-workers/requirements.txt`;
4. copia `flows/`, `api/`, `tests/`, `deploy.py` e as regras de risco;
5. define o comando padrão para iniciar um worker do pool `encontro-05`.

O Compose substitui esse comando padrão para iniciar a API no serviço
`openmeteo-api` ou para executar comandos pontuais, como o registro dos
deployments. Por isso, a mesma imagem pode atender a esses usos distintos.

O `.dockerignore` continua excluindo `carteira.csv`. O worker lê os registros
confirmados do SQLite montado em modo somente leitura, sem copiar a carteira
para a imagem; veja [Dockerfiles comentados](dockerfiles_comentados.md).

### Dockerfile da API e do painel

`dashboard/Dockerfile` tem uma etapa comum e dois destinos de build: `api` e
`dashboard`. O Compose seleciona o destino apropriado para cada imagem.
O painel instala dependências Python e Chromium para gerar PDFs; a API instala
apenas as dependências do worker necessárias ao serviço.

O Compose unificado dos workers adiciona o serviço `dashboard`. Ele usa
`target: dashboard`, aguarda a saúde da API Open-Meteo e publica a aplicação
em `127.0.0.1:8052`. O banco `data/calango.sqlite3` é montado em
`/app/data/calango.sqlite3`, e `carteira.csv` é montado como somente leitura
quando existe no host.

### Dockerfile da documentação

O arquivo `docs/Dockerfile` usa `python:3.12-slim`, instala as dependências de
`docs/requirements.txt`, copia os arquivos de documentação para `/docs` e
expõe a porta interna `8000`. O comando padrão inicia o servidor de
desenvolvimento MkDocs em `0.0.0.0:8000`; o Compose publica essa porta no host
como `8001`.

### `.dockerignore`

O `.dockerignore` na raiz do build exclui `.git`, arquivos `.env`, bytecode
Python, o site gerado e os dados persistidos. Isso reduz o contexto enviado ao
Docker e evita incluir credenciais locais na imagem. A chave OpenWeatherMap
deve continuar somente no Secret Block do Prefect; não a coloque no Dockerfile,
na imagem ou em arquivos versionados.
Arquivos temporários do Office como `~$arquivo.pptx` e apresentações `.pptx`
não são necessários às imagens e também são excluídos do contexto.

O requisito de documentação fixa `mkdocs-material==9.5.18` e
`pymdown-extensions>=10.16,<11`, combinação compatível nesta imagem. A versão
deve ser atualizada em conjunto; não misture PyMdown 11 com MkDocs Material
9.5 sem ajustar também o tema e testar o build estrito.

Os três Dockerfiles e o `.dockerignore` são apresentados e comentados em
[Dockerfiles comentados](dockerfiles_comentados.md). Para o código completo
dos três Compose, leia [Compose comentado](compose_comentado.md).

## Docker Compose

Docker Compose descreve e opera vários serviços relacionados usando um arquivo
YAML. Um serviço pode construir uma imagem, configurar variáveis de ambiente,
publicar portas, montar volumes, aguardar dependências e definir verificações
de saúde. Os serviços de um mesmo projeto Compose recebem uma rede padrão e
podem localizar uns aos outros pelo nome do serviço.

Este repositório mantém três Compose separados:

| Arquivo | Responsabilidade |
|---|---|
| `prefect/prefect-scheduler/docker-compose.scheduler.yml` | PostgreSQL, Prefect Server/API/UI e tentativa de inicialização do work pool. |
| `prefect/prefect-workers/docker-compose.worker.yml` | API Open-Meteo, painel Dash, réplicas dos workers, site MkDocs e volume dos snapshots. |
| `docker-compose.risco.yml` | Painel agroclimático e sua própria API meteorológica, isolados dos outros projetos. |

Essa separação permite escalar ou reiniciar os workers sem recriar o banco de
metadados e o servidor. Como são projetos Compose distintos, eles não compartilham
uma rede Docker automaticamente: os workers acessam o Prefect Server pela URL
`http://host.docker.internal:4200/api`. Já a API é localizada pelos workers
usando o DNS interno `http://openmeteo-api:8000`.

### Painel de risco agrícola

Na raiz do projeto, depois de gerar `data\calango.sqlite3` com
`uv run task dataset`, execute:

```powershell
$env:COMPOSE_BAKE=0
docker compose -f docker-compose.risco.yml build api
docker compose -f docker-compose.risco.yml build dashboard
docker compose -f docker-compose.risco.yml up -d --wait
docker compose -f docker-compose.risco.yml ps
```

O painel fica em [http://127.0.0.1:8051](http://127.0.0.1:8051). A API usa
apenas a rede interna do Compose; a pasta `data` é montada para preservar o
cadastro. O arquivo `.env` da raiz fornece `GROQ_API_KEY` ou `GROQ_API`, sem
ser copiado para a imagem. Em ambientes compartilhados, usuários com acesso
ao Docker podem inspecionar variáveis dos contêineres; proteja esse acesso.
Confira saúde, endpoints e critérios de teste no
[roteiro operacional](operacao_testes.md). Não execute testes de interrupção
ou mudança de escala em um ambiente compartilhado sem autorização.

Se o Docker Desktop no Windows falhar no build com erro de
`x-docker-expose-session-sharedkey`, tente, no mesmo terminal:

```powershell
$env:COMPOSE_BAKE = '0'
docker compose -f docker-compose.risco.yml build api
docker compose -f docker-compose.risco.yml build dashboard
docker compose -f docker-compose.risco.yml up -d --wait
```

Esse modo de build alternativo é uma solução de compatibilidade observada no
ambiente de desenvolvimento. O projeto não altera os containers dos outros
Compose, e a porta 8051 evita conflito com aplicações já usando a porta 8050.

## Serviços e comunicação

### Compose do scheduler

- **`postgres`**: usa `postgres:16-alpine`; lê as variáveis do arquivo local
  `.env` e persiste os metadados no volume nomeado `prefect_postgres`. O
  `healthcheck` executa `pg_isready`; o Prefect Server só inicia depois de o
  banco ficar saudável.
- **`prefect-server`**: usa a mesma versão Prefect 3.7.6 dos workers, conecta
  ao PostgreSQL pela rede interna do Compose e publica a porta `4200` do
  container no host. A verificação `/api/health` confirma que a API está pronta.
- **`prefect-init`**: serviço de execução única. Aguarda a saúde do servidor e
  tenta criar ou atualizar o work pool `encontro-05`. Seu comando atual mascara
  qualquer falha de criação com `|| echo`; estado de saída zero não prova que o
  pool foi criado. Verifique o pool e os logs antes de iniciar os deployments.

O arquivo `.env` deve ser criado a partir de
`prefect/prefect-scheduler/.env.example` e contém as configurações locais do
PostgreSQL. Não substitua um `.env` já configurado. O Compose usa esse arquivo
para interpolar as variáveis da conexão e o serviço PostgreSQL o recebe por
`env_file`.

### Compose dos workers

- **`openmeteo-api`**: executa `uvicorn api.app:app` na porta interna `8000`.
  A porta é publicada apenas em `127.0.0.1:8000`, e o healthcheck consulta
  `/health`.
- **`prefect-worker`**: inicia o comando padrão da imagem e conecta ao Prefect
  Server e à API usando as URLs definidas no serviço. `depends_on` aguarda a API
  ficar saudável antes de iniciar cada worker.
- **`dashboard`**: constrói a etapa `dashboard` de `dashboard/Dockerfile`, aguarda
  `openmeteo-api`, publica `127.0.0.1:8050` e monta o SQLite/carteira em
  `/app/data` e `/app/carteira.csv`.
- **`docs`**: constrói a imagem de MkDocs e publica `127.0.0.1:8001` para a
  porta interna `8000`.
- **`climate_data`**: volume nomeado montado em `/opt/prefect/data` em cada
  réplica do worker. Assim, coleta e processamento conseguem ler os mesmos
  snapshots.

A API e a documentação ficam vinculadas ao loopback do host; assim, elas não
são publicadas diretamente em todas as interfaces de rede. A UI do Prefect é
publicada como `4200:4200` pelo Compose do scheduler, sem restrição explícita
ao loopback. Dependendo da rede e do firewall, pode ficar acessível a outras
máquinas; proteja essa porta.

## Comandos usados no projeto

Execute os comandos abaixo na raiz do repositório. Os caminhos com barras
invertidas são próprios do PowerShell.

### Validar os arquivos Compose

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml config --quiet
docker compose -f prefect\prefect-workers\docker-compose.worker.yml config --quiet
```

`config --quiet` valida a sintaxe, a interpolação e a configuração final sem
imprimir todo o YAML. Um código de saída zero indica que a configuração foi
aceita.

### Construir as imagens

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build
```

O contexto de build é a raiz do projeto (`../..` relativo ao arquivo Compose).
O `dockerfile` seleciona `prefect/prefect-workers/Dockerfile.worker` para a
imagem da API/worker e `docs/Dockerfile` para o site. O Docker pode reutilizar
camadas que não mudaram. O build pode baixar dependências e não inicia os serviços.

### Iniciar os serviços

Os comandos abaixo alteram serviços e escala. Execute apenas em ambiente
autorizado, após preparar e validar a base de seguros compartilhada.

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml up -d
$env:COMPOSE_BAKE=0
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build openmeteo-api
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build prefect-worker
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build dashboard
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build docs
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --wait --scale prefect-worker=3
```

`up` cria e inicia os serviços; `-d` mantém os containers em segundo plano.
`--scale prefect-worker=3` cria três réplicas do serviço worker. O serviço não
define `container_name`, portanto pode ser replicado. A escala é manual e não
ajusta automaticamente com base em métricas.

Essa inicialização inclui o painel Dash no mesmo projeto Compose. Acesse
[http://127.0.0.1:8052](http://127.0.0.1:8052) depois que o healthcheck do
serviço `dashboard` estiver saudável.

### Iniciar apenas o painel Dash

Após a API deste Compose estar disponível:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build dashboard
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --force-recreate dashboard
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps dashboard
```

Para iniciar sem recriar a imagem:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d dashboard
```

### Iniciar somente a documentação

Para subir o MkDocs sem iniciar ou recriar a API e os workers:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d docs
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps docs
```

Quando o container estiver `Up`, abra [http://localhost:8001](http://localhost:8001)
no navegador. Para acompanhar a inicialização, use
`docker compose -f prefect\prefect-workers\docker-compose.worker.yml logs --tail 50 docs`.
O comando `docker compose -f prefect\prefect-workers\docker-compose.worker.yml stop docs`
para somente esse serviço, sem derrubar os demais.

### Registrar deployments

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm prefect-worker python deploy.py
```

`run` cria um container pontual a partir do serviço indicado e substitui seu
comando padrão pelo comando fornecido. `--rm` remove esse container ao terminar;
os serviços em execução e os volumes não são removidos.

### Consultar estado e logs

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml logs --tail 100
docker compose -f prefect\prefect-workers\docker-compose.worker.yml logs -f prefect-worker
```

`ps` mostra estado e saúde dos serviços e réplicas. `logs --tail 100` limita a
saída às últimas 100 linhas; `logs -f` acompanha as novas linhas em tempo real.
Para sair do acompanhamento, pressione `Ctrl+C`; isso não interrompe os
containers.

### Escalar workers

Os comandos desta seção alteram serviços e podem interromper runs. Use-os
somente em ambiente isolado e autorizado, preservando a escala original.

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --scale prefect-worker=4
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --scale prefect-worker=2
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --scale prefect-worker=3
```

As réplicas compartilham o pool `encontro-05` e o volume `climate_data`. A
redução de escala remove réplicas excedentes, mas não apaga os dados do volume.
Ao final do teste, restaure a quantidade operacional desejada.

### Parar e limpar

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml down
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml down
```

`down` para e remove containers e redes do projeto Compose, mas preserva volumes
nomeados. Para voltar a iniciar, execute `up -d` novamente. Os volumes contêm
dados distintos:

- `climate_data`: snapshots de coleta e decisões;
- `prefect_postgres`: deployments, runs, blocks, automations e outros metadados
  do Prefect.

**Atenção:** `down -v` também remove os volumes do Compose informado. No Compose
dos workers isso apaga os snapshots; no Compose do scheduler apaga o banco e o
histórico Prefect. Use-o apenas quando realmente quiser descartar esses dados.

## Comandos Docker úteis

Estes comandos ajudam na inspeção quando o Compose não fornece detalhes
suficientes:

```powershell
docker images
docker volume ls
docker inspect <container>
docker exec -it <container> sh
```

`docker images` lista imagens locais; `docker volume ls` lista volumes; `docker
inspect` exibe configuração detalhada de um recurso. `docker exec` abre um shell
no container em execução para diagnóstico. Substitua `<container>` pelo nome ou
ID mostrado em `docker compose ps`; saia do shell com `exit`. A saída completa
de `inspect` pode conter variáveis sensíveis: não a compartilhe.

### Referência rápida dos principais comandos

| Comando | Finalidade | Efeito e cuidados |
|---|---|---|
| `docker version` | Mostra versões do cliente e servidor Docker. | Somente consulta; exige Engine acessível para mostrar servidor. |
| `docker info` | Exibe informações do Engine. | Pode revelar caminhos e detalhes do ambiente. |
| `docker ps` | Lista containers em execução. | `docker ps -a` também mostra containers parados. |
| `docker images` | Lista imagens locais e tags. | Uma tag não garante uma versão imutável. |
| `docker logs --tail 100 <container>` | Mostra linhas recentes do container. | Logs podem conter dados sensíveis. |
| `docker stats --no-stream` | Mostra uma amostra de uso de recursos. | Uso instantâneo não é teste de escalabilidade. |
| `docker exec -it <container> sh` | Abre shell em um container ativo. | Comandos executados nele podem alterar arquivos ou dados montados. |
| `docker volume ls` | Lista volumes. | Não verifica se um backup é recuperável. |
| `docker system df` | Resume espaço usado pelo Docker. | Somente consulta; não remove recursos. |
| `docker compose -f <arquivo> config --quiet` | Valida configuração Compose sem imprimi-la. | Não testa build ou conectividade. |
| `docker compose -f <arquivo> build <serviço>` | Constrói a imagem de um serviço. | Pode baixar dependências; não inicia o serviço. |
| `docker compose -f <arquivo> up -d <serviço>` | Cria/inicia serviço em segundo plano. | Pode recriar containers ou iniciar dependências. |
| `docker compose -f <arquivo> ps` | Consulta o estado dos serviços. | `running` não equivale a `healthy`. |
| `docker compose -f <arquivo> logs --tail 100 <serviço>` | Consulta logs recentes do serviço. | Saída pode conter informações sensíveis. |
| `docker compose -f <arquivo> exec <serviço> <comando>` | Executa comando em container existente. | O comando pode alterar dados; não cria container pontual. |
| `docker compose -f <arquivo> run --rm <serviço> <comando>` | Executa comando em container pontual, removido ao terminar. | Pode iniciar dependências; volumes e dados persistem. |
| `docker compose -f <arquivo> stop <serviço>` | Para um serviço sem remover o container. | Interrompe operações em andamento. |
| `docker compose -f <arquivo> down` | Remove containers e rede do projeto. | Preserva volumes nomeados; `-v` também os remove. |

Substitua os itens entre `< >` por nomes reais **sem** os sinais angulares:
no PowerShell eles não são argumentos literais. Evite `docker system prune`,
remoção de imagens e volumes ou mudança de escala em um host compartilhado sem
revisar os recursos afetados e obter autorização.

## Fluxo operacional recomendado

1. Criar e conferir o `.env` local do PostgreSQL sem sobrescrever dados.
2. Validar ambos os Compose com `config --quiet`.
3. Iniciar o scheduler e aguardar o healthcheck do Prefect Server.
4. Preparar e validar a carteira simulada; construir e iniciar API, MkDocs e a
   escala desejada de workers.
5. Registrar deployments com o comando `run --rm`.
6. Conferir os serviços com `ps`, os logs e os endpoints documentados no
   [guia do usuário](guia_do_usuario.md).
7. Ao encerrar o ambiente, usar `down` sem `-v` para preservar auditoria e
   metadados.

