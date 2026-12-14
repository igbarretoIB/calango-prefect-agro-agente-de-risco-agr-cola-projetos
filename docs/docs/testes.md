# Testes automatizados e evidências

Esta página liga cada comportamento ao método de teste, mostra trechos de
código e registra a saída observada. Os módulos completos são publicados em
[Código e docstrings](codigo.md); as capturas, logs e resultados de execução
estão em [Evidências](evidencias.md) e no
[PDF completo](assets/evidencias.pdf).

## Suíte atual do projeto

Com `uv sync` concluído, execute `uv run task coverage-headless` para testar
base, painel, agente, API, flows e PDF e gerar `htmlcov/index.html`. Para abrir
o relatório em uma janela, use `uv run task coverage` após instalar o Chromium
do Playwright. A execução da etapa do painel registrou **31 testes aprovados**
e **62% de cobertura de linhas** no escopo configurado; chamadas Groq foram
simuladas. Após a etapa Docker, foram **33 testes aprovados** com **62%** de
cobertura. O Ruff é executado por `uv run task lint` em `src`, `scripts`,
`dashboard` e `agente`. Os exemplos de execução Docker abaixo são registros
anteriores e não representam a contagem atual da suíte.

## Suíte do worker e da API

Execute na raiz do repositório, pelo PowerShell:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm prefect-worker python -m unittest discover -s tests -v
```

Saída observada:

```text
Ran 12 tests in 2.415s
OK
```

Foi exibido também um `StarletteDeprecationWarning` sobre o uso de `httpx` no
`TestClient`; ele não causou falha e a suíte terminou com código `0`.

| Código de teste | O que verifica | Resultado observado |
|---|---|---|
| `WeatherApiTests.test_returns_exact_historical_and_forecast_windows` | Schema e totais para 30 dias anteriores e 7 previstos | `ok`, HTTP 200, 30/7 itens, 60.0 mm/3.5 mm no fixture |
| `WeatherApiTests.test_rejects_incomplete_provider_series` | Rejeição de séries Open-Meteo incompletas | `ok`, HTTP 502 |
| `WeatherApiTests.test_rejects_coordinates_outside_geographic_range` | Limites geográficos FastAPI | `ok`, HTTP 422 |
| `CollectionFlowTests.test_exactly_twenty_percent_failures_still_completes` | Limite inclusivo de 20% | `ok`, flow `Completed` e coleta parcial persistida |
| `CollectionFlowTests.test_more_than_twenty_percent_persists_partial_result_then_fails` | Falha acima de 20% | `ok`, parcial salvo e flow `Failed` em 40% |
| `PipelineLogicTests.test_decisions_separate_payout_alert_and_manual_review` | Pagamento, alerta e revisão manual | `ok`, categorias e valores esperados |
| `PipelineLogicTests.test_deduplicates_municipalities_and_rejects_coordinate_conflicts` | Agrupamento e coordenadas inconsistentes | `ok` |
| `PipelineLogicTests.test_failure_threshold_is_strictly_greater_than_twenty_percent` | Comparação estrita do percentual | `ok` |
| `PipelineLogicTests.test_reference_timestamp_uses_sao_paulo_calendar_date` | Normalização de timestamp para o fuso | `ok` |
| `PipelineLogicTests.test_temperature_difference_must_be_strictly_above_three_degrees` | Regra de suspeita `> 3 °C` | `ok` |
| `OpenWeatherSecurityTests.test_http_error_does_not_expose_key_or_request_url` | Erro HTTP sem URL ou chave na mensagem | `ok`, HTTP 401 simulado |
| `SnapshotStorageTests.test_preserves_run_history_and_reads_latest_snapshot` | Arquivos versionados e `latest.json` | `ok` |

### Exemplo: teste de contrato da API

O teste injeta um mock HTTP no lugar do provedor externo e verifica tanto o
contrato como os limites das séries. Esse trecho é do teste
`test_returns_exact_historical_and_forecast_windows`:

```python
self.assertEqual(result.status_code, 200)
body = result.json()
self.assertEqual(body["temperature_current_c"], 22.5)
self.assertEqual(body["rainfall_last_30d_mm"], 60.0)
self.assertEqual(body["rainfall_next_7d_mm"], 3.5)
self.assertEqual(len(body["daily_history"]), 30)
self.assertEqual(len(body["daily_forecast"]), 7)
```

O resultado `ok` indica que a resposta simulada produziu 30 itens de histórico,
7 itens de previsão e totais consistentes; não representa uma nova consulta ao
Open-Meteo.

### Exemplo: limite estrito de falhas

`failure_rate_exceeded` é usado pelos flows e testado diretamente:

```python
self.assertFalse(failure_rate_exceeded(1, 5))  # 20%: permitido
self.assertTrue(failure_rate_exceeded(2, 5))   # 40%: excede o limite
```

O teste do flow cobre também os efeitos: no primeiro caso o estado final é
`Completed`; no segundo, o snapshot parcial é salvo antes do `RuntimeError`,
e o estado final é `Failed`.

### Exemplo: segurança da chave

O teste `test_http_error_does_not_expose_key_or_request_url` simula HTTP 401 e
verifica a mensagem levantada pelo helper OpenWeatherMap:

```python
self.assertNotIn(secret, str(context.exception))
self.assertNotIn("api.openweathermap.org", str(context.exception))
self.assertIn("HTTP 401", str(context.exception))
```

Saída observada: o teste terminou `ok`. A chave usada é apenas um valor
sentinela de teste; nenhuma credencial real foi impressa.

## Cenários Prefect controlados

O harness `tests.evidence_scenarios` executa os flows reais com responses
controladas. O teste comprova o registro de município suspeito, falha isolada,
alertas e a transição para `Failed` quando mais de 20% falham.

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml run --rm --no-deps prefect-worker python -m tests.evidence_scenarios
```

Trecho do próprio harness que valida os resultados:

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

SCENARIO=coleta-acima-limite STATUS=Failed
FALHAS=5/20 (25.0%)
DETALHES=Coleta interrompida: 5 de 20 municípios falharam (mais de 20%).
INDENIZACAO_AUTOMATICA=nao iniciada para a run Failed de teste
```

São dados simulados em memória; o harness usa um Secret de teste e diretório
temporário, não consulta os provedores e não dispara a Automation de produção.
Veja capturas e logs em [Evidências](evidencias.md#7-cenarios-controlados-de-suspeita-falha-e-alerta).

## Gerador PDF

O teste de capa valida que o gerador usa os logos Calango Agro e PUC Minas,
remove os metadados do topo do corpo e preserva o título uma única vez:

```powershell
python -m unittest discover -s pdf\tests -v
```

Saída observada:

```text
test_title_becomes_cover_and_uses_calango_agro_assets ... ok
Ran 1 test
OK
```

## Docker, documentação e OpenAPI

As configurações Compose foram verificadas com `config --quiet` (código `0`),
e o build do MkDocs foi executado com `mkdocs build --strict` sem erro.
Healthcheck local da API respondeu `{"status": "ok"}`; `/openapi.json`
publicou `/health` e `/v1/weather`; Swagger UI `/docs` e ReDoc `/redoc`
responderam HTTP `200`.

Essas verificações não substituem uma consulta meteorológica: `/health`
confirma somente que o processo da API está disponível. O código completo
utilizado nos testes e as docstrings correspondentes estão em
[Código e docstrings](codigo.md).

## Capturas e saídas completas

A página [Evidências](evidencias.md) mostra as capturas do Prefect UI, escala
de workers, saídas de execução e os dados controlados. O arquivo
[evidencias.pdf](assets/evidencias.pdf) reúne a versão completa para download.
