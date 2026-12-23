# Calango Agro

Painel local de clima e produtividade agrícola, com mapas, agente LangChain/Groq
e relatório PDF. O projeto aproveita a API e o pipeline Prefect da versão
anterior, mantendo o painel e suas referências separados das decisões de apólices.

## Requisitos

- Python 3.12 e [uv](https://docs.astral.sh/uv/).
- Docker Desktop e Compose v2 para execução em containers.
- Acesso à internet para dados meteorológicos, mapas e malhas municipais.
- Chave Groq para o agente e o relatório; o relatório também requer Prefect.

## Início rápido

No PowerShell, na raiz do projeto, para preparar a base local:

```powershell
uv sync
uv run task dataset
```

### Aplicação sem workers do Prefect

Para subir somente a API e o painel Dash:

```powershell
$env:COMPOSE_BAKE=0
docker compose -f docker-compose.risco.yml build api
docker compose -f docker-compose.risco.yml build dashboard
docker compose -f docker-compose.risco.yml up -d --wait
```

Abra [o painel local](http://127.0.0.1:8051). Esse modo não inicia Prefect
Server, PostgreSQL, work pool, workers nem deployments. A geração de cadastro
e relatório pode exigir o Prefect configurado.

Se o Docker Desktop informar `x-docker-expose-session-sharedkey`, não use
`up --build` nesta versão do Docker Compose: construa os serviços
separadamente com `COMPOSE_BAKE=0` e depois execute `up` sem `--build`.

### Aplicação completa com Prefect e workers

1. Configure o arquivo usado pelo servidor Prefect:

```powershell
Copy-Item prefect\prefect-scheduler\.env.example prefect\prefect-scheduler\.env
```

2. Suba Prefect Server, PostgreSQL e o work pool:

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml up -d --build --wait
```

3. Suba API, painel, workers e documentação:

```powershell
$env:COMPOSE_BAKE=0
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build openmeteo-api
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build prefect-worker
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build dashboard
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build docs
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --wait --scale prefect-worker=3
```

No `--scale`, use sempre `nome-do-servico=numero`; por exemplo,
`--scale prefect-worker=3`. Não use `--scale prefect-worker` como valor isolado.

4. Registre a coleta diária e o processamento de apólices:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm prefect-worker python deploy.py
```

Endereços da aplicação completa:

- Painel: <http://127.0.0.1:8052>
- API: <http://127.0.0.1:8000>
- Documentação: <http://127.0.0.1:8001>
- Prefect: <http://127.0.0.1:4200>

Não execute simultaneamente os dois modos de painel se a configuração compartilhar
a mesma base, pois o modo isolado usa a porta `8051` e o modo completo usa `8052`.

Para usar o agente, configure `GROQ_API_KEY` ou `GROQ_API` no `.env` local;
`GROQ_MODEL` é opcional. Nunca publique a chave. Ao gerar um relatório, o
Prefect também deve estar acessível. Para criar e configurar suas próprias
chaves Groq, LangSmith e OpenWeatherMap, consulte
[Chaves de API](docs/docs/chaves_api.md).

O Compose completo lê o `.env` da raiz para o serviço `dashboard`. Depois de
alterar a chave, recrie o dashboard:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --force-recreate dashboard
```

## Documentação e testes

- [Documentação MkDocs: início](docs/docs/index.md)
- [Guia do usuário](docs/docs/guia_do_usuario.md)
- [Bibliotecas e ferramentas](docs/docs/bibliotecas.md)
- [Componentes e fluxo de dados](docs/docs/componentes.md)
- [Bases climáticas e IBGE](docs/docs/bases_de_dados.md)
- [Referência do código](docs/docs/codigo.md)
- [Testes operacionais: Docker, concorrência, escala e falhas](docs/docs/operacao_testes.md)
- Registros de construção: arquivos numerados em `docs/`.

Para servir o site pelo Compose:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --build docs
```

Abra [a documentação local](http://127.0.0.1:8001). Para os testes e o
relatório de cobertura, use `uv run task coverage-headless`; para o linter,
`uv run task lint`. Veja os pré-requisitos do navegador e outros comandos no
[guia](docs/docs/guia_do_usuario.md).

O serviço `docs` copia as páginas na imagem: após editar a documentação,
reconstrua-o com o comando acima em um ambiente autorizado. Uma instância já
em execução não recebe automaticamente as alterações dos arquivos locais.

## Limitações

As comparações são exploratórias e a produtividade é uma referência
estadual histórica, não previsão municipal. Respostas de IA exigem revisão
humana e não constituem diagnóstico agronômico, laudo ou decisão de seguro.
