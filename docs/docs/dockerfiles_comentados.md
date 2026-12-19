# Dockerfiles e contexto de build

Esta página apresenta o código de **todos os três Dockerfiles do repositório**.
Os blocos reproduzem suas instruções e acrescentam comentários explicativos;
os caminhos que começam por `/` pertencem ao container Linux. Para comandos
de operação no Windows, veja [Docker e Docker Compose](docker.md).

## Como o build funciona

1. `docker build` envia ao mecanismo Docker o **contexto** indicado no fim
   do comando, depois de aplicar `.dockerignore`.
2. `FROM` escolhe a imagem inicial. `WORKDIR` define o diretório de trabalho.
3. `COPY` lê arquivos do contexto; não lê caminhos arbitrários fora dele.
   `RUN` executa um comando durante o build e cria uma camada.
4. `ENV` define variáveis na imagem e `CMD` sugere o comando padrão do
   container, que o Compose pode substituir. `EXPOSE` documenta uma porta
   interna, mas **não publica** essa porta no host.
5. Docker pode reutilizar camadas em cache. Alterar dependências ou arquivos
   copiados invalida as camadas afetadas.

As definições Compose determinam o contexto; `dockerfile` é relativo a esse
contexto. O build pode baixar imagens e pacotes. Não coloque senhas em
`ARG`, `ENV`, arquivos copiados ou logs.

## 1. Imagem da API e do painel

Arquivo: `dashboard/Dockerfile`. As instruções são do projeto; os comentários
foram acrescentados para explicar cada etapa.

```dockerfile
# Etapa comum: Python enxuto e uv instalado no Python do sistema.
FROM python:3.12-slim AS base
# Evita arquivos .pyc e mantém saída Python sem buffer para logs.
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir uv==0.11.14

# Destino api: selecionado por target: api no Compose.
FROM base AS api
WORKDIR /app
# Copia só o manifesto da API antes de instalar, favorecendo o cache.
COPY prefect/prefect-workers/requirements.txt ./requirements.txt
RUN uv pip install --system --no-cache -r requirements.txt
COPY prefect/prefect-workers/api/ ./api/
# Escuta dentro do container; não publica a porta por si só.
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]

# Destino dashboard: compartilha a base, mas não deriva da etapa api.
FROM base AS dashboard
WORKDIR /app
# O lockfile orienta a instalação reproduzível das dependências de produção.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
# Bibliotecas de sistema e navegador necessários para renderizar o PDF.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1
RUN /app/.venv/bin/python -m playwright install --with-deps chromium
# O código é copiado depois da instalação para preservar o cache de dependências.
COPY src/ ./src/
COPY agente/ ./agente/
COPY dashboard/ ./dashboard/
CMD ["/app/.venv/bin/python", "-m", "dashboard.app"]
```

O Compose da raiz usa `target: api` ou `target: dashboard`. `--locked` exige
um lockfile coerente; `--no-dev` exclui o grupo de desenvolvimento. O build
do painel pode demorar e exige downloads de pacotes, Chromium e bibliotecas
do sistema. O banco SQLite não está na imagem: é fornecido por montagem do
diretório `data` no Compose.

## 2. Imagem do worker e da API climática

Arquivo: `prefect/prefect-workers/Dockerfile.worker`.

```dockerfile
# Versão do Prefect alinhada à imagem usada pelo servidor.
FROM prefecthq/prefect:3.7.6-python3.12
WORKDIR /opt/prefect

# Instala FastAPI, Requests e Uvicorn, conforme o arquivo de requisitos.
COPY prefect/prefect-workers/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia módulos, testes, registro de deployments e regras de risco.
COPY prefect/prefect-workers/flows/ ./flows/
COPY prefect/prefect-workers/api/ ./api/
COPY prefect/prefect-workers/tests/ ./tests/
COPY prefect/prefect-workers/deploy.py .
COPY src/risco.py ./src/risco.py

# Comando padrão; o Compose substitui para iniciar a API.
CMD ["prefect", "worker", "start", "--pool", "encontro-05"]
```

O processo de worker consome trabalho do pool `encontro-05`. A API usa a mesma
imagem com outro comando. Os snapshots são escritos em um volume, não na camada
gravável do container.

### Falha anterior do build: carteira excluída

Em 14/12/2026, foi executado a partir da raiz, sem substituir serviços e com
rede desativada para etapas `RUN`:

```powershell
docker build --network=none --progress=plain -f prefect\prefect-workers\Dockerfile.worker .
```

Saída relevante **observada**:

```text
COPY carteira.csv .
ERROR: ... "/carteira.csv": not found
CopyIgnoredFile: Attempting to Copy file "carteira.csv" that is excluded by .dockerignore
```

Na versão anterior, o `.dockerignore` excluía a carteira enquanto o `COPY` a
exigia. O Dockerfile foi alterado para não copiar a carteira; o worker recebe
o SQLite em montagem de somente leitura. Containers com a imagem antiga só
terão o comportamento novo após reconstrução e recriação autorizadas.

## 3. Imagem da documentação

Arquivo: `docs/Dockerfile`.

```dockerfile
# Python e diretório de trabalho da documentação.
FROM python:3.12-slim
WORKDIR /docs

# Instala o tema e plugins do MkDocs.
COPY docs/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia configuração, páginas e recursos da documentação.
COPY docs/ .

# Códigos consultados pelo mkdocstrings para gerar referências.
COPY prefect/prefect-workers/api/ ./prefect/prefect-workers/api/
COPY prefect/prefect-workers/flows/ ./prefect/prefect-workers/flows/
COPY prefect/prefect-workers/tests/ ./prefect/prefect-workers/tests/
COPY prefect/prefect-workers/deploy.py ./prefect/prefect-workers/deploy.py
COPY pdf/ ./pdf/
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY dashboard/ ./dashboard/
COPY agente/ ./agente/
COPY docs/app.py ./docs/app.py
COPY docs/serve_docs.py ./docs/serve_docs.py

# Apenas documenta a porta interna; Compose faz a publicação.
EXPOSE 8000
CMD ["mkdocs", "serve", "--dev-addr=0.0.0.0:8000"]
```

O Compose publica essa porta em `127.0.0.1:8001`. Como não há bind mount das
páginas, alterações locais só aparecem no serviço após atualizar sua imagem e
recriar o container. Essa operação interrompe brevemente a documentação;
execute apenas com autorização em ambiente compartilhado:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --no-deps --build docs
```

`--no-deps` evita iniciar dependências; a opção não impede a recriação de
`docs`. Esse comando não reconstrói o worker.

## 4. `.dockerignore`

Arquivo real na raiz, reproduzido abaixo:

```dockerignore
# Repositório e arquivos locais de configuração/segredo.
.git
.env
.env.*
**/.env
**/.env.*

# Artefatos Python e dados gerados não necessários para construir as imagens.
**/__pycache__
**/*.py[cod]
site
data
carteira.csv
.venv
.pytest_cache
.ruff_cache
.coverage
htmlcov
```

O arquivo reduz o contexto e exclui dados e configurações locais das imagens
construídas a partir da raiz. Ele **não protege** dados montados em tempo de
execução, valores de variáveis ou segredos já existentes em outras imagens.
A exclusão de `carteira.csv` evita copiá-la para a imagem; ela não impede
montagens explícitas em tempo de execução.
