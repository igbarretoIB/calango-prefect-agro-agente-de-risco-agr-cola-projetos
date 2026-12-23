# Verificações Docker observadas

Registro realizado em **14/12/2026**, no Windows com PowerShell, na raiz do
projeto. Os comandos abaixo são os efetivamente executados; as saídas são
trechos relevantes, sem credenciais. Valores de contagem, versões e saúde
podem mudar. `HTTP 200`, integridade e TLS não garantem o funcionamento de
todas as operações de negócio. Para o procedimento completo, inclusive testes
que requerem ambiente isolado, consulte o [roteiro](operacao_testes.md).

## 1. Configuração e estado dos serviços

**Entrada:**

```powershell
docker --version
docker compose version
docker compose -f docker-compose.risco.yml config --quiet
Write-Output "config painel exit=$LASTEXITCODE"
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml config --quiet
Write-Output "config scheduler exit=$LASTEXITCODE"
docker compose -f prefect\prefect-workers\docker-compose.worker.yml config --quiet
Write-Output "config workers exit=$LASTEXITCODE"
docker compose -f docker-compose.risco.yml ps --format 'table {{.Service}}\t{{.State}}\t{{.Health}}'
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml ps --format 'table {{.Service}}\t{{.State}}\t{{.Health}}'
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps --format 'table {{.Service}}\t{{.State}}\t{{.Health}}'
```

**Saída observada:**

```text
Docker version 29.1.4-rd, build 3c6914c
Docker Compose version v5.0.1
config painel exit=0
config scheduler exit=0
config workers exit=0
SERVICE     STATE     <no value>
api         running   healthy
dashboard   running   healthy
SERVICE          STATE     <no value>
postgres         running   healthy
prefect-server   running   healthy
SERVICE          STATE     <no value>
docs             running
openmeteo-api    running   healthy
prefect-worker   running
prefect-worker   running
prefect-worker   running
```

O cabeçalho `<no value>` foi emitido pelo Compose usado. `docs` e workers
estavam em execução, mas não possuem healthcheck nesse Compose; `running`
não equivale a `healthy`.

## 2. Painel, Prefect, API e documentação no host

**Entrada:**

```powershell
$urls = @('http://127.0.0.1:8052/','http://127.0.0.1:8052/_dash-layout','http://127.0.0.1:4200/api/health','http://127.0.0.1:8000/health','http://127.0.0.1:8001/operacao_testes/')
foreach ($url in $urls) {
    try {
        $r = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 15
        Write-Output "$url HTTP $($r.StatusCode)"
    } catch {
        Write-Output "$url ERRO: $($_.Exception.Message)"
    }
}
```

**Saída observada:**

```text
http://127.0.0.1:8052/ HTTP 200
http://127.0.0.1:8052/_dash-layout HTTP 200
http://127.0.0.1:4200/api/health HTTP 200
http://127.0.0.1:8000/health HTTP 200
http://127.0.0.1:8001/operacao_testes/ HTTP 200
```

O loop exibe falhas individualmente; confira cada linha, pois ele não define
por si só um código de saída de falha. A API publicada na porta 8000 pertence
ao Compose dos workers, não é a instância interna do painel.

### Build estrito do MkDocs

**Entrada:**

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml exec -T docs mkdocs build --strict --site-dir /tmp/calango-validacao
```

**Saída observada — trecho:**

```text
INFO    -  Building documentation to directory: /tmp/calango-validacao
INFO    -  Documentation built in 2.34 seconds
```

O build ocorreu no container de documentação, sem alterar os outros serviços.

## 3. Painel conectado à API e ao Prefect

**Entrada:**

```powershell
@'
import os, urllib.request
for label, url in [('API', os.environ['OPENMETEO_API_URL'] + '/health'), ('Prefect', os.environ['PREFECT_API_URL'] + '/health')]:
    with urllib.request.urlopen(url, timeout=10) as response:
        print(f'{label}: HTTP {response.status}')
'@ | docker compose -f docker-compose.risco.yml exec -T dashboard /app/.venv/bin/python -
```

**Saída observada:**

```text
API: HTTP 200
Prefect: HTTP 200
```

## 4. Caminho real painel → API → Open-Meteo

**Entrada:**

```powershell
@'
import json, os, urllib.request
url = os.environ['OPENMETEO_API_URL'] + '/v1/weather?latitude=-19.92&longitude=-43.94'
with urllib.request.urlopen(url, timeout=50) as response:
    data = json.load(response)
    print(f"Painel -> API -> Open-Meteo: HTTP {response.status}; historico={len(data['daily_history'])}; previsao={len(data['daily_forecast'])}")
'@ | docker compose -f docker-compose.risco.yml exec -T dashboard /app/.venv/bin/python -
```

**Saída observada:**

```text
Painel -> API -> Open-Meteo: HTTP 200; historico=30; previsao=7
```

A consulta usa coordenadas públicas de exemplo, acessa a internet e reflete
as condições do momento. Não valida todas as cidades nem a qualidade climática.

## 5. Integridade e tabelas SQLite

**Entrada:**

```powershell
@'
import sqlite3
with sqlite3.connect('file:/app/data/calango.sqlite3?mode=ro', uri=True) as db:
    print('integrity_check:', db.execute('PRAGMA integrity_check').fetchone()[0])
    for table in ('municipios_referencia', 'clima_mensal', 'produtividade_estadual', 'cadastro_municipios'):
        print(table, 'registros:', db.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0])
'@ | docker compose -f docker-compose.risco.yml exec -T dashboard /app/.venv/bin/python -
```

**Saída observada:**

```text
integrity_check: ok
municipios_referencia registros: 5570
clima_mensal registros: 66840
produtividade_estadual registros: 3564
cadastro_municipios registros: 21
```

O acesso foi somente de leitura. A integridade estrutural e as contagens não
validam a qualidade ou atualização dos registros.

## 6. PostgreSQL e leitura do work pool

**Entrada:**

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml exec -T postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
try {
    $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:4200/api/work_pools/encontro-05' -TimeoutSec 15
    Write-Output "Prefect work pool: HTTP $($r.StatusCode)"
} catch {
    Write-Output "Prefect work pool: ERRO $($_.Exception.Message)"
    exit 1
}
```

**Saída observada:**

```text
/run/postgresql:5432 - accepting connections
Prefect work pool: HTTP 200
```

`pg_isready` verifica prontidão, não autenticação completa nem integridade do
banco. A leitura do work pool exercita a API e o armazenamento de metadados,
mas não executa um deployment.

## 7. As três réplicas dos workers

**Entrada:**

```powershell
for ($i = 1; $i -le 3; $i++) {
    Write-Output "Worker $i"
    @'
import os, urllib.request
for label, url in [('API', os.environ['OPENMETEO_API_URL'] + '/health'), ('Prefect', os.environ['PREFECT_API_URL'] + '/health')]:
    with urllib.request.urlopen(url, timeout=10) as response:
        print(f'{label}: HTTP {response.status}')
'@ | docker compose -f prefect\prefect-workers\docker-compose.worker.yml exec -T --index $i prefect-worker python -
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
```

**Saída observada:**

```text
Worker 1
API: HTTP 200
Prefect: HTTP 200
Worker 2
API: HTTP 200
Prefect: HTTP 200
Worker 3
API: HTTP 200
Prefect: HTTP 200
```

**Entrada — acesso ao volume sem escrita:**

```powershell
for ($i = 1; $i -le 3; $i++) {
    Write-Output "Worker $i"
    @'
import os
path = os.environ['CLIMATE_DATA_DIR']
print('Volume disponivel:', os.path.isdir(path))
print('Permissao de escrita:', os.access(path, os.W_OK))
'@ | docker compose -f prefect\prefect-workers\docker-compose.worker.yml exec -T --index $i prefect-worker python -
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
```

**Saída observada:**

```text
Worker 1
Volume disponivel: True
Permissao de escrita: True
Worker 2
Volume disponivel: True
Permissao de escrita: True
Worker 3
Volume disponivel: True
Permissao de escrita: True
```

`os.access` verifica permissões, mas não grava um snapshot nem comprova
recuperação após falhas. A conexão HTTP também não comprova que cada worker
executou uma run ou que as tasks ocorreram em paralelo.

## 8. Chromium e geração de PDF

**Entrada:**

```powershell
@'
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.set_content('<title>Teste</title><p>PDF</p>')
    pdf = page.pdf()
    print('Chromium:', page.title(), '| PDF valido:', pdf.startswith(b'%PDF-'))
    browser.close()
'@ | docker compose -f docker-compose.risco.yml exec -T dashboard /app/.venv/bin/python -
```

**Saída observada:**

```text
Chromium: Teste | PDF valido: True
```

Este teste verifica a inicialização e o cabeçalho PDF, não um relatório real,
mapas externos, a análise da Groq ou a aparência final do arquivo.

## 9. Conexões TLS de serviços externos

**Entrada — container do painel:**

```powershell
@'
import os, socket, ssl
print('Groq configurada:', bool(os.environ.get('GROQ_API_KEY') or os.environ.get('GROQ_API')))
print('LangSmith habilitado:', os.environ.get('LANGSMITH_TRACING', '').lower() == 'true')
for host in ('api.groq.com', 'api.smith.langchain.com', 'tile.openstreetmap.org', 'gibs.earthdata.nasa.gov'):
    try:
        with socket.create_connection((host, 443), timeout=10) as raw:
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host):
                print(f'{host}: TLS OK')
    except (OSError, ssl.SSLError) as exc:
        print(f'{host}: {type(exc).__name__}')
'@ | docker compose -f docker-compose.risco.yml exec -T dashboard /app/.venv/bin/python -
```

**Saída observada:**

```text
Groq configurada: True
LangSmith habilitado: False
api.groq.com: TLS OK
api.smith.langchain.com: TLS OK
tile.openstreetmap.org: TLS OK
gibs.earthdata.nasa.gov: TLS OK
```

**Entrada — OpenWeatherMap a partir do worker:**

```powershell
@'
import socket, ssl
host = 'api.openweathermap.org'
with socket.create_connection((host, 443), timeout=10) as raw:
    with ssl.create_default_context().wrap_socket(raw, server_hostname=host):
        print(f'{host}: TLS OK')
'@ | docker compose -f prefect\prefect-workers\docker-compose.worker.yml exec -T --index 1 prefect-worker python -
```

**Saída observada:**

```text
api.openweathermap.org: TLS OK
```

Nenhuma pergunta foi enviada à Groq e nenhuma chave foi transmitida nesses
testes TLS. `Groq configurada` apenas indica que existe uma variável não vazia;
não comprova autenticação, modelo ou resposta. O LangSmith estava desativado:
não foi testada entrega de rastros. O teste captura erros por host e imprime a
classe da falha; confira todas as linhas.

## 10. Falhas e persistência com dados simulados

**Entrada:**

```powershell
uv run pytest -q prefect\prefect-workers\tests\test_collection_flow.py prefect\prefect-workers\tests\test_logic.py prefect\prefect-workers\tests\test_storage.py
```

**Saída observada — trechos:**

```text
Coleta finalizada: 1/5 municípios falharam (20.0%).
Finished in state Completed()
Coleta finalizada: 2/5 municípios falharam (40.0%).
Finished in state Failed(...)
8 passed, 2 warnings in 13.90s
```

O estado `Failed` é esperado no cenário simulado acima de 20%; a suíte
passou. Os futures são simulados e um servidor temporário Prefect foi usado.
Os avisos de depreciação não fizeram os testes falharem.

**Entrada:**

```powershell
uv run pytest -q dashboard\test_app.py dashboard\test_relatorio.py agente\test_chat.py
```

**Saída observada — trecho:**

```text
43 passed, 1 warning in 12.67s
```

Os testes também registraram erros simulados e, depois, avisos de conexão ao
endpoint local de teste do LangSmith; não representam uma consulta real à
Groq. Chamadas, provedores e arquivos são simulados conforme cada teste.

## 11. Não executado neste ambiente compartilhado

- **Escala e interrupção de containers:** não executadas, para não afetar
  outros usuários ou interromper runs. Portanto não há saída observada nem
  medição de capacidade.
- **Sobreposição real de tasks e Automation:** não executadas nesta
  verificação. Três workers conectados não provam concorrência nem capacidade
  para 400 municípios.
- **Chat, relatório completo, autenticação Groq/OpenWeatherMap e entrega
  LangSmith reais:** não executados; o teste de TLS não comprova esses fluxos.
- **Teste de escrita no volume e recuperação após perda:** não executado.

Para esses cenários, use o [roteiro em ambiente isolado](operacao_testes.md)
e registre os resultados reais quando forem executados.
