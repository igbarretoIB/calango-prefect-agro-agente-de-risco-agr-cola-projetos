# Problema e decisões de arquitetura

## Contexto

O painel responde à necessidade de reunir, em uma interface única, clima
observado e previsto, comparações históricas, municípios e produtividade
estadual. Ele usa uma base SQLite para os dados importados, uma API para o
clima e um agente para explicar o contexto selecionado. Os relatórios combinam
esses dados com uma análise gerada pelo agente.

Esse painel é exploratório: não calcula previsão municipal de produtividade,
não substitui avaliação profissional e mostra apenas simulações de indenização
com limites aleatórios, sem constituir decisão contratual.

### Pipeline climático

Consultas por município precisam lidar com falhas de provedores e preservar uma
trilha auditável. Divergências entre fontes exigem conferência antes de
classificar o seguro simulado. A capacidade do pipeline não foi certificada
por teste de carga.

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
  repetidas ficam preservadas em arquivos separados, mas execuções simultâneas
  da mesma data podem alterar qual coleta é lida por `latest.json`.
- A validação cruzada usa temperatura atual, conforme o requisito, e não
  substitui validação/calibração das estações e produtos meteorológicos.
