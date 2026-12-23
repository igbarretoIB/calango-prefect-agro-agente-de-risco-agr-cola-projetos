# Docker Compose: arquivos comentados

Docker Compose descreve serviços, redes, volumes, configurações e dependências
em YAML. Os três arquivos abaixo pertencem a projetos Compose distintos.
Os blocos reproduzem suas configurações; os comentários foram acrescentados ou
resumidos para explicar cada chave. Não contêm valores reais de credenciais.

## Conceitos para ler os arquivos

| Chave | Significado |
|---|---|
| `services` | Serviços e as configurações usadas para criar containers. |
| `image` | Nome ou tag da imagem utilizada ou produzida. |
| `build.context` | Diretório enviado ao build, após aplicar `.dockerignore`. |
| `dockerfile` | Arquivo de build, relativo ao contexto. |
| `target` | Etapa nomeada do Dockerfile com múltiplos estágios. |
| `command` | Substitui o `CMD` padrão da imagem. |
| `environment` / `env_file` | Fornecem variáveis ao processo no container; não são cofres. |
| `ports` | Publica `IP_do_host:porta_do_host:porta_do_container`. |
| `volumes` | Monta um volume nomeado ou um caminho do host no container. |
| `healthcheck` | Executa uma verificação periódica de saúde dentro do container. |
| `depends_on` | Define dependências de inicialização; não resolve todas as falhas posteriores. |
| `restart` | Define quando o Docker tenta reiniciar um container parado. |

O nome de um serviço pode ser resolvido via DNS na rede padrão **do mesmo
projeto Compose**. `localhost` dentro de um container aponta para esse próprio
container, não para o host ou outro serviço.

## 1. Painel agroclimático e API

Arquivo: `docker-compose.risco.yml`. O código abaixo inclui todas as chaves
do arquivo e comentários didáticos.

```yaml
# Nome do projeto Compose e prefixo dos recursos gerenciados.
name: calango-agro-risco

services:
  api:
    image: calango-agro-risco-api:local
    build:
      context: .
      dockerfile: dashboard/Dockerfile
      target: api
    # Verifica a API a partir do próprio container.
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)"]
      interval: 10s
      timeout: 5s
      retries: 6
    restart: unless-stopped

  dashboard:
    image: calango-agro-risco-dashboard:local
    build:
      context: .
      dockerfile: dashboard/Dockerfile
      target: dashboard
    # Espera o healthcheck inicial da API ser bem-sucedido.
    depends_on:
      api:
        condition: service_healthy
    environment:
      DASH_HOST: "0.0.0.0"
      OPENMETEO_API_URL: "http://api:8000"
      PREFECT_API_URL: ${PREFECT_API_URL:-http://host.docker.internal:4200/api}
      GROQ_API_KEY: ${GROQ_API_KEY:-}
      GROQ_API: ${GROQ_API:-}
      GROQ_MODEL: ${GROQ_MODEL:-}
      LANGSMITH_TRACING: ${LANGSMITH_TRACING:-false}
      LANGSMITH_API_KEY: ${LANGSMITH_API_KEY:-}
      LANGSMITH_API: ${LANGSMITH_API:-}
      LANGSMITH_ENDPOINT: ${LANGSMITH_ENDPOINT:-https://api.smith.langchain.com}
      LANGSMITH_AGENT_ID: ${LANGSMITH_AGENT_ID:-calango-agro}
      LANGSMITH_AGENT_ENVIRONMENT: ${LANGSMITH_AGENT_ENVIRONMENT:-local}
    # A porta do host só aceita conexões no loopback.
    ports:
      - "127.0.0.1:8051:8050"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    # Banco e cadastro no diretório local; carteira somente leitura.
    volumes:
      - ./data:/app/data
      - ./carteira.csv:/app/carteira.csv:ro
    healthcheck:
      test: ["CMD", "/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8050/', timeout=5)"]
      interval: 10s
      timeout: 5s
      retries: 6
      start_period: 30s
    restart: unless-stopped
```

### Explicação do fluxo

1. `target` constrói duas imagens a partir do mesmo Dockerfile, conforme
   [as etapas documentadas](dockerfiles_comentados.md#1-imagem-da-api-e-do-painel).
2. A API escuta na porta 8000 da rede interna. Ela não tem `ports`, portanto
   esse arquivo não a publica diretamente no host.
3. O painel aguarda a API saudável e a consulta em `http://api:8000`. O
   healthcheck verifica disponibilidade HTTP, não correção das previsões.
4. `127.0.0.1:8051:8050` publica apenas no loopback do host. `DASH_HOST`
   permite ao processo escutar na interface interna do container.
5. `${VAR:-valor}` usa o valor disponível para interpolação ou o padrão se
   ausente/vazio; não grava a chave no YAML. O ambiente do shell e o `.env`
   do Compose participam da interpolação. Variáveis em containers podem ser
   acessíveis a quem tem acesso ao Docker: não compartilhe `docker inspect`.
6. `./data` é um **bind mount**: alterações no SQLite são persistidas no host.
   `:ro` torna a carteira somente leitura dentro do container; não criptografa
   o conteúdo. `.dockerignore` limita o build, não os bind mounts de execução.
7. `depends_on` controla a espera na inicialização; não garante recuperação
   automática da aplicação quando um provedor cair depois.

## 2. Servidor Prefect e PostgreSQL

Arquivo: `prefect/prefect-scheduler/docker-compose.scheduler.yml`. Os comentários
originais foram condensados; chaves e comandos estão preservados.

```yaml
services:
  postgres:
    image: postgres:16-alpine
    container_name: prefect-postgres
    restart: unless-stopped
    # Variáveis para o processo PostgreSQL; mantenha o arquivo protegido.
    env_file: .env
    volumes:
      - prefect_postgres:/var/lib/postgresql/data
    healthcheck:
      # $$ passa o caractere $ ao shell do container.
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 10

  prefect-server:
    image: prefecthq/prefect:3.7.6-python3.12
    container_name: prefect-server
    restart: unless-stopped
    depends_on:
      postgres:
        condition: service_healthy
    environment:
      PREFECT_API_DATABASE_CONNECTION_URL: postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      PREFECT_SERVER_API_HOST: "0.0.0.0"
      PREFECT_UI_API_URL: "http://localhost:4200/api"
    command: prefect server start --host 0.0.0.0
    ports:
      - "4200:4200"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:4200/api/health')"]
      interval: 5s
      timeout: 5s
      retries: 12

  prefect-init:
    image: prefecthq/prefect:3.7.6-python3.12
    container_name: prefect-init
    restart: "no"
    depends_on:
      prefect-server:
        condition: service_healthy
    environment:
      PREFECT_API_URL: "http://prefect-server:4200/api"
    command: >
      bash -c "
        prefect work-pool create encontro-05 --type process --overwrite ||
        echo 'pool ja existe, seguindo'
      "

volumes:
  prefect_postgres:
```

### Explicação do fluxo

1. `postgres` persiste metadados no volume nomeado `prefect_postgres`.
   `env_file` fornece variáveis ao container. A interpolação `${...}` do
   `prefect-server` é feita pelo Compose, antes de criar containers; ela não é
   alimentada automaticamente por `env_file` de outro serviço.
2. `pg_isready` verifica se o PostgreSQL aceita conexões; `$$` evita que o
   Compose substitua essas variáveis antes de o shell no container avaliá-las.
3. O servidor só inicia após a verificação de saúde do banco, usa
   `postgres:5432` na rede interna e fornece API e UI. `PREFECT_UI_API_URL`
   aponta para a URL que o navegador, não outro container, usa.
4. `"4200:4200"` não especifica loopback. A porta pode ficar acessível na rede
   do host, conforme configuração do Docker e firewall; restrinja o acesso.
5. `prefect-init` termina após tentar criar ou atualizar o pool. O `|| echo`
   também mascara erros que **não** são “pool já existe”; um status de saída
   bem-sucedido não comprova criação. Confira o pool no Prefect e os logs.
6. `container_name` fixa nomes e pode causar conflito entre projetos ou impedir
   réplicas do mesmo serviço. O volume mantém dados após `down` sem `-v`.

## 3. Workers, API Open-Meteo, painel Dash e documentação

Arquivo: `prefect/prefect-workers/docker-compose.worker.yml`.

```yaml
name: parte2-workers

services:
  openmeteo-api:
    image: calango-agro-worker:local
    build:
      context: ../..
      dockerfile: prefect/prefect-workers/Dockerfile.worker
    # Substitui o CMD do worker para servir a API.
    command: ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]
    ports:
      - "127.0.0.1:8000:8000"
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  prefect-worker:
    image: calango-agro-worker:local
    build:
      context: ../..
      dockerfile: prefect/prefect-workers/Dockerfile.worker
    depends_on:
      openmeteo-api:
        condition: service_healthy
    environment:
      PREFECT_API_URL: http://host.docker.internal:4200/api
      OPENMETEO_API_URL: http://openmeteo-api:8000
      CLIMATE_DATA_DIR: /opt/prefect/data
      CARTEIRA_DB: /opt/prefect/carteira/calango.sqlite3
    restart: unless-stopped
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - climate_data:/opt/prefect/data
      - ../../data:/opt/prefect/carteira:ro

  dashboard:
    image: calango-agro-dashboard:local
    build:
      context: ../..
      dockerfile: dashboard/Dockerfile
      target: dashboard
    env_file:
      - path: ../../.env
        required: false
    depends_on:
      openmeteo-api:
        condition: service_healthy
    environment:
      DASH_HOST: "0.0.0.0"
      DASH_PORT: "8050"
      CALANGO_DB: "/app/data/calango.sqlite3"
      OPENMETEO_API_URL: "http://openmeteo-api:8000"
      PREFECT_API_URL: ${PREFECT_API_URL:-http://host.docker.internal:4200/api}
    ports:
      - "127.0.0.1:8052:8050"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    volumes:
      - ../../data:/app/data
      - ../../carteira.csv:/app/carteira.csv:ro
    healthcheck:
      test:
        - CMD
        - /app/.venv/bin/python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8050/', timeout=5)"
      interval: 10s
      timeout: 5s
      retries: 6
      start_period: 30s
    restart: unless-stopped

  docs:
    build:
      context: ../..
      dockerfile: docs/Dockerfile
    ports:
      - "127.0.0.1:8001:8000"
    restart: unless-stopped

volumes:
  climate_data:
```

### Explicação do fluxo

1. `../..` é relativo ao diretório do arquivo Compose e alcança a raiz do
   repositório, que será o contexto do build. O `dockerfile` é relativo a
   essa raiz.
2. `openmeteo-api` e `prefect-worker` referem-se à mesma tag de imagem;
   o primeiro substitui o comando padrão pelo Uvicorn. O worker mantém o
   comando de pool definido na imagem.
3. O worker precisa de leitura e escrita no SQLite compartilhado da pasta
   `data`; por isso o Compose monta o diretório sem `:ro`. O arquivo
   `carteira.csv` não é incluído na imagem. O build da versão anterior falhava
   por tentar copiar um arquivo excluído; veja a
   [evidência histórica](dockerfiles_comentados.md#falha-anterior-do-build-carteira-excluida).
4. Como o scheduler está em outro projeto Compose, o worker acessa o Prefect
   através da porta publicada no host via `host.docker.internal`. A API do
   mesmo projeto é acessada por `openmeteo-api` na rede interna.
5. O dashboard lê `/app/.env` por meio de `env_file: ../../.env`, relativo ao
   diretório do arquivo Compose. Isso fornece Groq e LangSmith sem fixar
   credenciais na imagem. Após alterar o arquivo, recrie o dashboard.
6. Todas as réplicas compartilham `climate_data`. O volume persiste quando
   containers são recriados, mas `down -v` o apaga.
7. `docs` não tem healthcheck definido: `running` significa que o processo
   está ativo, não que todas as páginas carregaram. Sua porta fica em
   `127.0.0.1:8001`.
8. `dashboard` usa a etapa `dashboard` do Dockerfile multistage. O container
   aguarda `openmeteo-api`, monta `../../data` em `/app/data`, monta
   `../../carteira.csv` em `/app/carteira.csv` e publica a porta `8050`
   somente no loopback do host. A aplicação recebe `DASH_HOST=0.0.0.0` para
   aceitar conexões na rede interna do container e `CALANGO_DB` para localizar
   a base SQLite montada. As chaves Groq/LangSmith vêm do ambiente do Compose
   e não são copiadas para a imagem.

## Validação sem expor configurações

Na raiz do repositório, os comandos a seguir verificam a configuração sem
imprimir o YAML interpolado, que pode conter credenciais:

```powershell
docker compose -f docker-compose.risco.yml config --quiet
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml config --quiet
docker compose -f prefect\prefect-workers\docker-compose.worker.yml config --quiet
```

Confira `$LASTEXITCODE` após cada comando: zero indica que aquela configuração
foi aceita. Isso **não** testa build, rede, credenciais, saúde ou execução de
fluxos. Para comandos e saídas efetivamente observados, consulte
[Verificações Docker](verificacao_docker.md).
