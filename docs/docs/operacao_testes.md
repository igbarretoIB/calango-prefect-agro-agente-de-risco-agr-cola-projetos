# Roteiro de testes operacionais

Este roteiro cobre o painel e, separadamente, o pipeline climático de apólices.
Execute os comandos no **PowerShell, na raiz do projeto**. Registre data,
ambiente, comando, resultado, duração e limitações de cada execução. Resultados
históricos em [Evidências](evidencias.md) não comprovam a execução atual.
Os comandos e as saídas observadas na verificação de 14/12/2026 estão em
[Verificações Docker observadas](verificacao_docker.md).

!!! warning "Use um ambiente isolado para testes que alteram serviços"
    Em ambiente compartilhado, não escale, interrompa ou reinicie serviços,
    nem execute deployments sem autorização. Uma coleta real concluída pode
    disparar a Automation de indenizações, acessar provedores e alterar
    snapshots. Use dados sintéticos, um servidor Prefect e volumes de teste
    isolados. Não altere a carteira ou credenciais de produção.

## 1. Verificar Docker e serviços

Pré-requisitos: Docker Desktop iniciado; o painel e os demais serviços devem
ter sido iniciados conforme o [guia do usuário](guia_do_usuario.md). Consulte
a saúde sem reiniciar serviços:

```powershell
docker version
docker compose version
docker compose -f docker-compose.risco.yml config --quiet
docker compose -f docker-compose.risco.yml ps
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml ps
docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
```

`config --quiet` deve terminar com código zero. No Compose do painel, `api` e
`dashboard` devem estar `healthy`; o healthcheck confirma disponibilidade do
processo, não a qualidade dos dados ou dos provedores. No scheduler, verifique
PostgreSQL e Prefect Server; um serviço de inicialização já encerrado não
implica falha. Confira workers disponíveis na UI do Prefect e a documentação
na porta 8001. Se algum serviço não estiver saudável, consulte logs limitados:

```powershell
docker compose -f docker-compose.risco.yml logs --tail 50 api dashboard
docker compose -f prefect\prefect-scheduler\docker-compose.scheduler.yml logs --tail 50 prefect-server
docker compose -f prefect\prefect-workers\docker-compose.worker.yml logs --tail 50 prefect-worker
```

Os logs podem conter informações sensíveis. Revise antes de compartilhá-los.

## 2. Verificar endpoints

```powershell
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8051/).StatusCode
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:4200/api/health).StatusCode
Invoke-RestMethod http://127.0.0.1:8000/health
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8001/).StatusCode
```

Espera-se HTTP 200 para as páginas e `status: ok` na API do Compose dos workers.
A API interna do painel é outra instância: sua saúde é verificada no passo 1.
Portas não disponíveis indicam que o respectivo Compose não foi iniciado ou
que houve falha; consulte os logs. Para testar o fornecedor real, execute:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/v1/weather?latitude=-19.92&longitude=-43.94"
```

Essa chamada acessa a internet e o Open-Meteo. Verifique a data, os valores e
as séries retornadas; um `/health` bem-sucedido não garante essa integração.
O resultado depende do provedor, do momento e da rede.

## 3. Executar testes automatizados

Com Python 3.12, `uv sync` e Chromium do Playwright instalados:

```powershell
uv run pytest -q dashboard\test_app.py dashboard\test_relatorio.py agente\test_chat.py
uv run pytest -q prefect\prefect-workers\tests
uv run task lint
uv run task coverage-headless
```

Se o Chromium não estiver instalado, use `uv run playwright install chromium`.
O último comando executa a suíte configurada, gera `htmlcov\index.html` e
verifica sua abertura em navegador headless. Para abri-lo em uma janela use
`uv run task coverage`; feche a janela para encerrar. Esses testes usam mocks
em várias integrações e **não medem desempenho nem comprovam respostas reais**
da Groq ou dos provedores. Verifique o código de saída de cada comando; uma
porcentagem antiga de cobertura não é o resultado atual.

## 4. Concorrência das tasks do pipeline climático

O flow submete uma task por município único com `capturar_municipio.submit()`.
Isso permite sobreposição das tasks dentro de uma execução; vários workers
permitem atender runs distintas. Aumentar workers, por si só, não prova que
uma única run ficou mais rápida.

1. Em Prefect e volume **isolados**, com carteira sintética, prepare os
   deployments conforme o [guia](guia_do_usuario.md). Confirme o destino da
   Automation antes de executar qualquer flow.
2. Em ambiente isolado, prepare respostas meteorológicas controladas e uma
   carteira sintética compatível com os campos atuais. Execute a coleta nesse
   ambiente, sem conectar a servidores, credenciais ou volumes de produção.
3. Na UI, abra a run de coleta e examine horários de início e fim
   das tasks. Intervalos sobrepostos são evidência de concorrência **nessa
   execução**. O estado `Completed`, por si só, não garante sobreposição
   ou desempenho.
4. Anote quantidade de municípios, limites de concorrência, duração e
   eventuais retries. Não exponha dados ou credenciais em capturas.

Os testes de limiar em `test_collection_flow.py` simulam os futures e não
medem concorrência real. O repositório não fornece atualmente um cenário
automatizado de medição de concorrência atualizado para a carteira vigente.

## 5. Escalabilidade dos workers

Este projeto oferece **escala manual**, não autoscaling nem capacidade
certificada. Não há teste de carga automatizado ou meta de throughput no
repositório. Para experimentar em um Compose e work pool isolados:

1. Registre o número original de workers, CPU e memória disponíveis. Defina
   previamente carga sintética, duração, métricas e limites aceitáveis.
2. Observe réplicas e recursos sem alterar serviços:

    ```powershell
    docker compose -f prefect\prefect-workers\docker-compose.worker.yml ps
    docker stats --no-stream
    ```

3. Somente no ambiente isolado e autorizado, varie a escala com
   `docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --scale prefect-worker=2 --no-recreate prefect-worker`.
   Confira os workers no pool e repita com outro número escolhido para o teste.
   Reduzir a escala remove réplicas e pode interromper runs em andamento.
4. Compare o mesmo conjunto de **runs independentes**: duração total, taxa de
   conclusão, falhas, retries e uso de recursos. Não execute coletas reais da
   mesma data simultaneamente: o processamento usa `latest.json`, não um ID
   de snapshot específico.
5. Ao terminar, aguarde as runs e restaure a escala original no ambiente de
   teste. Registre se houve ganho ou gargalo; não extrapole para 400 municípios
   sem medir esse volume e os limites das APIs.

## 6. Resiliência e falhas controladas

Os cenários locais abaixo não dependem de chaves reais:

```powershell
uv run pytest -q prefect\prefect-workers\tests\test_collection_flow.py prefect\prefect-workers\tests\test_logic.py prefect\prefect-workers\tests\test_storage.py
uv run pytest -q dashboard\test_app.py dashboard\test_relatorio.py
```

| Cenário | Resultado esperado | Limite da verificação |
|---|---|---|
| Exatamente 20% das coletas falham | Coleta conclui; resultados parciais são persistidos. | Falhas e futures simulados. |
| Mais de 20% falham | Snapshot parcial é salvo e a coleta termina com falha. | A Automation real não é exercitada pelo teste unitário. |
| Temperaturas diferem mais de 3 °C | Município fica suspeito e vai para conferência manual. | Regra de teste, não diagnóstico da fonte. |
| API climática indisponível | Painel informa a falha e mantém visualizações disponíveis. | Serviço simulado no teste. |
| Falha no agente ou PDF | Erro é apresentado e relatório não é entregue como sucesso. | Não valida a disponibilidade real da Groq. |
| Persistência | Snapshots versionados e `latest.json` são lidos no teste. | Não comprova recuperação após falha física de disco. |

Para verificar Automation, reinício ou interrupção de containers,
use somente ambiente isolado e autorizado; confirme depois o estado das runs,
o snapshot e a recuperação. Não conclua que a recuperação é automática apenas
por existir `restart: unless-stopped`.

## 7. Validar o painel e o relatório

Siga o [passo a passo do painel](guia_do_usuario.md#11-painel-agroclimatico-local).
Confira cadastro, filtros, clima, mapa, limites e botão de centralização. Após
configurar Groq e Prefect, envie uma pergunta sem dados pessoais e gere um PDF.
Confira no arquivo os dados selecionados, gráficos, análise e limitações.
Chamadas reais podem gerar custos e enviar dados à Groq e, se ativado, ao
LangSmith. Erros de rede ou credenciais devem aparecer ao usuário; não
considere conteúdo gerado por IA como laudo.
