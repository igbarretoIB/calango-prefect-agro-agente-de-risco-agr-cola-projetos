# Evidências de testes e execução

Esta página reúne os comandos reproduzíveis, trechos de código relacionados,
saídas observadas e capturas da interface. A referência automática dos módulos
e testes está em [Código e docstrings](codigo.md); o
[PDF completo](assets/evidencias.pdf) contém o relatório de evidências
entregue na raiz do projeto.

> As capturas e valores meteorológicos reais identificam execuções feitas em
> 13/12/2026. Os cenários de suspeita, falha HTTP e alertas estão identificados
> como **simulados**; não representam medições nem chamadas de falha reais aos
> provedores.

## 1. Testes automatizados

Código relacionado: módulos `tests.test_api`, `tests.test_collection_flow`,
`tests.test_logic`, `tests.test_openweathermap` e `tests.test_storage`. As
classes e métodos completos, com docstrings e fonte, estão em
[Código e docstrings](codigo.md#codigo-dos-testes).

Comando executado no container do worker:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm prefect-worker python -m unittest discover -s tests -v
```

Saída observada:

```text
test_rejects_coordinates_outside_geographic_range ... ok
test_rejects_incomplete_provider_series ... ok
test_returns_exact_historical_and_forecast_windows ... ok
test_exactly_twenty_percent_failures_still_completes ... ok
test_more_than_twenty_percent_persists_partial_result_then_fails ... ok
test_decisions_separate_payout_alert_and_manual_review ... ok
test_deduplicates_municipalities_and_rejects_coordinate_conflicts ... ok
test_failure_threshold_is_strictly_greater_than_twenty_percent ... ok
test_reference_timestamp_uses_sao_paulo_calendar_date ... ok
test_temperature_difference_must_be_strictly_above_three_degrees ... ok
test_http_error_does_not_expose_key_or_request_url ... ok
test_preserves_run_history_and_reads_latest_snapshot ... ok

Ran 12 tests in 2.415s
OK
```

Foi emitido um `StarletteDeprecationWarning` sobre o uso de `httpx` no
`TestClient`; não afetou os testes (código final `0`).

### Código exercitado e o que a saída comprova

O teste da API usa um payload HTTP simulado e verifica o total acumulado e o
tamanho das séries. A asserção central é:

```python
self.assertEqual(result.status_code, 200)
self.assertEqual(body["rainfall_last_30d_mm"], 60.0)
self.assertEqual(body["rainfall_next_7d_mm"], 3.5)
self.assertEqual(len(body["daily_history"]), 30)
self.assertEqual(len(body["daily_forecast"]), 7)
```

Os testes de limite de falhas constroem cinco municípios: um resultado com
uma falha (20%) conclui; dois resultados com falha (40%) persistem o parcial e
levantam `RuntimeError`. A regra medida é:

```python
self.assertFalse(failure_rate_exceeded(1, 5))
self.assertTrue(failure_rate_exceeded(2, 5))
```

O teste de segurança força HTTP 401 e confirma que a mensagem não contém a
chave de teste nem o host do provedor:

```python
self.assertNotIn(secret, str(context.exception))
self.assertNotIn("api.openweathermap.org", str(context.exception))
self.assertIn("HTTP 401", str(context.exception))
```

O teste de snapshots grava duas execuções, carrega `latest.json` e confirma
que os dois arquivos versionados permanecem disponíveis. A saída `ok` em cada
caso indica que as respectivas asserções passaram; não significa que essas
chamadas usaram provedores externos.

## 2. Testes do gerador PDF

O módulo `pdf.tests.test_generate_report_pdf` verifica a capa e os logos
selecionados pelo gerador.

```powershell
python -m unittest discover -s pdf\tests -v
```

Saída observada:

```text
test_title_becomes_cover_and_uses_calango_agro_assets ... ok
Ran 1 test
OK
```

## 3. Docker e MkDocs

Os arquivos de configuração foram validados e as imagens foram construídas:

```powershell
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml config --quiet
docker compose -f prefect\prefect-workers\docker-compose.worker.yml config --quiet
docker compose -f prefect\prefect-workers\docker-compose.worker.yml build
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
```

Resultados observados: ambos os `config --quiet` terminaram com código `0`;
PostgreSQL, Prefect Server e API ficaram `healthy`; os workers e o serviço
MkDocs ficaram `Up`. Após adicionar a geração automática das referências
Python, o site foi reconstruído em modo estrito:

```text
INFO - Building documentation to directory: /docs/site
INFO - Documentation built in 1.47 seconds
```

O serviço `docs` respondeu HTTP `200` em `http://localhost:8001`; a página de
APIs e a navegação de código foram abertas no browser integrado.

## 4. API FastAPI, OpenAPI e provedores

Verificações locais:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/openapi.json
```

Saída observada:

```text
Health: ok
OpenAPI operations: /health, /v1/weather
Swagger UI /docs: HTTP 200
ReDoc /redoc: HTTP 200
```

A consulta meteorológica real registrada no PDF foi:

```text
Weather: reference=2026-12-13
         history=30 days / 280.4 mm
         forecast=7 days / 65.9 mm
         current=29.9 C
Open-Meteo API health: ok
Prefect API health: True
```

Esses números são a resposta daquela consulta e podem mudar. O contrato e as
funções Python estão descritos em [APIs meteorológicas e OpenAPI](api.md) e
gerados a partir das docstrings em [Código e docstrings](codigo.md#api-fastapi).

## 5. Execução real do Prefect

O run real `victorious-dalmatian` executou 21 tasks e concluiu. A Automation
“Processar indenizações após coleta concluída” iniciou `nondescript-sparrow`,
que também concluiu. Foram processados 20 municípios e 40 apólices; 12
indenizações somaram R$ 325.050,00.

![Tasks da coleta real](assets/evidencias/01-coleta-tarefas.png)

![Run de coleta concluído](assets/evidencias/02-coleta-concluida.png)

![Run real de indenizações concluído](assets/evidencias/03-indenizacoes-concluidas.png)

![Automation configurada](assets/evidencias/04-automacao-habilitada.png)

## 6. Agendamento, Secret Block e workers

O deployment usa agenda diária às 06:00 em `America/Sao_Paulo`. O Secret Block
está cadastrado com o valor mascarado; nenhuma chave é incluída nestas imagens.

![Workers do work pool](assets/evidencias/05-workers-online.png)

![Secret Block mascarado](assets/evidencias/06-secret-mascarado.png)

![Agendamento diário](assets/evidencias/07-agendamento-diario.png)

A escala manual foi verificada pelo Compose: quatro workers, redução para
dois e restauração para três. A contagem exata dos containers foi confirmada
com `docker compose ps`; a UI Prefect mantém temporariamente heartbeats
históricos dos workers removidos.

![Escala para quatro workers](assets/evidencias/08-workers-escalados-4.png)

![Worker removido após scale-down](assets/evidencias/09-workers-reduzidos-2.png)

![Três workers restaurados](assets/evidencias/10-workers-restaurados-3.png)

![Worker ativo na UI](assets/evidencias/11-status-online-prefect.png)

## 7. Cenários controlados de suspeita, falha e alerta

O harness `tests.evidence_scenarios` chama os flows reais com respostas
simuladas, um Secret sentinela somente em memória e snapshots temporários. Não
usa a chave ativa, não chama os provedores e não dispara a Automation de
produção.

Comando:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm --no-deps prefect-worker python -m tests.evidence_scenarios
```

Trecho do código de verificação do cenário:

```python
if suspects != [SUSPECT_MUNICIPALITY]:
    raise RuntimeError("The controlled suspect was not detected.")
if failures != [FAILED_MUNICIPALITY]:
    raise RuntimeError("The controlled provider failure was not recorded.")
```

Saída observada:

```text
SCENARIO=coleta-controlada STATUS=Completed
MUNICIPIOS_SUSPEITOS=["Unaí"]
MUNICIPIOS_FALHOS=["Janaúba"]
FALHAS=1/20

SCENARIO=decisoes-controladas STATUS=Completed
DECISOES: indenizacoes=34, alertas=2, conferencia_manual=4
ALERTA_DEMONSTRACAO=Uberaba; chuva_30d=190.0mm; previsao_7d=2.0mm

SCENARIO=coleta-acima-limite STATUS=Failed
MUNICIPIOS_FALHOS=["Janaúba", "Januária", "Teófilo Otoni",
                   "Governador Valadares", "Varginha"]
FALHAS=5/20
DETALHES=Coleta interrompida: 5 de 20 municípios falharam (mais de 20%).
INDENIZACAO_AUTOMATICA=nao iniciada para a run Failed de teste
```

As temperaturas e chuvas desses cenários são fixtures artificiais: Unaí
recebeu uma divergência simulada de 4 °C; Janaúba recebeu HTTP 503; Uberaba
foi usado para exercitar a regra de alerta.

![Run controlada com município suspeito](assets/evidencias/13-coleta-suspeito-controlada.png)

![Run controlada acima do limite em estado Failed](assets/evidencias/12-coleta-falha-controlada.png)

![Decisões controladas com alertas e revisões](assets/evidencias/14-decisoes-alertas-controladas.png)

## 8. Logs e arquivos complementares

Os logs Prefect registraram a divergência, as tentativas, a falha isolada, o
resultado de decisões e a interrupção acima de 20%:

```text
Unaí: diferença=4.00 °C — SUSPEITO
Falha na coleta de Janaúba: API Open-Meteo indisponível para este município.
Coleta finalizada: 1/20 municípios falharam (5.0%).
Resultado: 34 indenizações, 2 alertas e 4 conferências manuais.
Coleta finalizada: 5/20 municípios falharam (25.0%).
Coleta interrompida: 5 de 20 municípios falharam (mais de 20%).
Finished in state Failed
```

Consulte também [Testes](testes.md), [Código e docstrings](codigo.md) e o
[PDF completo de evidências](assets/evidencias.pdf).
