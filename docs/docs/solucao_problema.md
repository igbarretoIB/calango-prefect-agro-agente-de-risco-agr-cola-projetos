# Problema e decisões de arquitetura

## Contexto

A coleta inicial atende 40 apólices em 20 municípios, mas depende de um notebook
e de uma execução sequencial. A próxima safra deve escalar para 400 municípios.
Um dado isolado incorreto pode gerar pagamento indevido e decisões contestadas
precisam ser demonstráveis.

## Decisões por risco

| Problema observado | Decisão | Resultado esperado |
|---|---|---|
| Coleta sequencial não escala | `capturar_municipio.submit()` no Prefect para municípios únicos | Consultas concorrentes sem threads manuais |
| Uma falha interrompe tudo | Retry de duas tentativas por task e captura de erros por município | Falhas pontuais ficam registradas e não descartam os demais resultados |
| Mais de 20% falham | O flow guarda o snapshot e então termina em `Failed` | Incidente sistêmico não inicia indenização |
| Pagamento sem conferência | Compara temperatura Open-Meteo/OpenWeatherMap; divergência `> 3 °C` exige conferência | Município suspeito não gera pagamento nem alerta |
| Sem trilha de auditoria | Snapshots JSON versionados por data num volume persistente compartilhado | Coleta e decisão podem ser consultadas por qualquer worker |
| Chave em código/logs | Secret Block e erros de OpenWeatherMap sem URL ou corpo da resposta | A credencial não fica em código, CSV, imagem ou logs |
| Cálculo manual | Segundo flow independente, disparado por Automation apenas no estado `Completed` | Decisões repetíveis e ligadas ao resultado coletado |
| Várias apólices por município | Agrupa por nome e valida coordenadas antes das consultas | Cada município é consultado uma única vez |

## Limites e premissas

- A API do Open-Meteo não exige credencial. A chave do OpenWeatherMap deve ser
  cadastrada localmente no Secret Block do Prefect.
- Os workers deste Compose compartilham um volume Docker local; para workers
  distribuídos em hosts diferentes, substitua-o por armazenamento de objetos ou
  filesystem distribuído.
- O snapshot diário mais recente é consumido pela Automation. Execuções
  repetidas ficam preservadas em arquivos separados.
- A validação cruzada usa temperatura atual, conforme o requisito, e não
  substitui validação/calibração das estações e produtos meteorológicos.
