# Componentes e fluxo de dados

## Visão geral

```mermaid
flowchart LR
    Fontes["CSV climático + planilhas estaduais"] --> Importacao["src.dataset"]
    Importacao --> Base["SQLite: data/calango.sqlite3"]
    Geobr["geobr: malha municipal"] --> Cadastro["src.municipios"]
    Cadastro --> Base
    Base --> Servicos["dashboard.servicos"]
    Meteo["Open-Meteo"] --> API["API FastAPI"]
    API --> Servicos
    Servicos --> Painel["Painel Dash"]
    Geobr --> Painel
    Painel --> Chat["agente.chat: LangChain + Groq"]
    Painel --> Relatorio["Prefect: fluxo do relatório"]
    Relatorio --> Chat
    Relatorio --> PDF["Chromium: PDF"]
```

O fluxo do painel consulta a API diretamente. O pipeline anterior usa a mesma
implementação de API, mas possui workers, snapshots e regras próprias de
apólice; não utiliza o SQLite do painel como fonte de decisões.

## Mapa dos diretórios

| Caminho | Responsabilidade |
|---|---|
| `src/dataset.py` | Importar CSV climático e planilhas anuais ao SQLite. |
| `src/municipios.py` | Cadastro, catálogo, malha, ponto representativo, centroide e limites. |
| `src/indicadores.py` | Consultar culturas e rendimentos e calcular referências estaduais. |
| `dashboard/servicos.py` | Consultar a API e reunir clima e referências no contexto do painel. |
| `dashboard/app.py` | Layout Dash, callbacks, filtros, mapas, gráficos, conversa e download. |
| `dashboard/fluxo_relatorio.py` | Orquestrar a recuperação do recorte, a análise e a geração do PDF. |
| `dashboard/relatorio.py` | Montar HTML, gráficos e análise Markdown e imprimir PDF no Chromium. |
| `agente/chat.py` | Validar a conversa e consultar o agente Groq com dados selecionados. |
| `prefect/prefect-workers/api/` | API climática FastAPI usada pelo painel e pelos workers. |
| `prefect/prefect-workers/flows/` | Coleta, persistência de snapshots e decisões do pipeline anterior. |
| `pdf/` | Gerador separado para PDFs de documentação, não o relatório do painel. |
| `scripts/coverage_report.py` | Executar testes com cobertura e abrir o HTML com Playwright. |
| `docs/` | Fonte MkDocs, configuração e registros numerados de construção. |

As assinaturas e docstrings das funções principais estão em
[Código e docstrings](codigo.md).

## Importação e persistência

`src.dataset.rebuild_database` cria as tabelas caso necessário e substitui,
em uma transação, os dados importados de `municipios_referencia`,
`clima_mensal` e `produtividade_estadual`. As fontes são o CSV de climatologia
municipal e as planilhas `2023.xlsx`, `2024.xlsx` e `2025.xlsx`. Uma falha na
importação interrompe a transação. Ausências conhecidas não são convertidas
em rendimento positivo; o abacaxi usa `frutos/ha`.

`cadastro_municipios` é independente das tabelas reimportadas e preserva as
coordenadas cadastradas. Ao iniciar o painel, municípios de `carteira.csv`
são adicionados sem sobrescrever cadastros existentes e Luiziânia/SP é
garantida como padrão. A carteira não é alterada. O volume `./data` do Compose
do painel persiste o SQLite; os snapshots dos workers ficam em outro volume.

## Município, clima e indicadores

1. O catálogo de municípios vem da base histórica; o cadastro usa o código
   IBGE e uma coordenada representativa obtida na malha geobr 2020.
2. O mapa calcula separadamente o **centroide** da geometria projetada e
   desenha o limite simplificado. O centroide pode ficar fora do município.
   As coordenadas cadastradas continuam sendo usadas na consulta climática
   e no mapa do relatório.
3. `consultar_clima` consulta `/v1/weather` na API interna com as coordenadas
   cadastradas. `montar_contexto` combina a resposta com a cultura e as
   referências locais; o dia comparado é o último dia completo da série.
4. A temperatura de referência é a média simples das médias municipais da UF
   para o mês. Para chuva, a média mensal estadual é dividida pelo número de
   dias do mês: uma aproximação, não uma normal diária medida.
5. O rendimento apresentado é a média simples dos valores positivos
   disponíveis entre 2023 e 2025 para a cultura e a UF. É uma referência
   estadual histórica, não medição ou previsão da cidade.

Os valores meteorológicos são modelados pelo Open-Meteo. As médias climáticas
locais são referentes a 1975–2024; a disponibilidade e a atualidade dependem
das fontes fornecidas. Esses indicadores não são diagnóstico ou decisão.

## Conversa com o agente

Ao enviar uma pergunta, o painel fornece à função `responder` o contexto
agregado da seleção e o histórico recente; a ferramenta do agente devolve
esse mesmo contexto. A chamada usa LangChain e `ChatGroq`, com
`openai/gpt-oss-120b` como padrão configurável por `GROQ_MODEL`. O rastreamento
LangSmith é opcional e desativado por padrão; quando ativado, registra a
execução completa do agente, com o contexto, a conversa e as respostas.

O histórico fica em memória na aba, com até dez trocas, e é reiniciado ao
trocar de cidade ou cultura. Não inclua dados pessoais, de apólices nem
credenciais. A pergunta, o histórico recente e os dados selecionados são
enviados à Groq; respostas exigem revisão humana.

## Relatório PDF

O painel assina o recorte carregado e verifica cidade e cultura ao gerar o
relatório. O flow Prefect `gerar-relatorio-agroclimatico` executa três etapas:
recuperar o recorte temporário, solicitar a análise e gerar o PDF. O recorte
e as figuras ficam em memória no processo durante a execução e são removidos
ao final; o parâmetro registrado no flow é apenas um identificador temporário.

O HTML reúne tabelas, gráficos Plotly, mapa OpenStreetMap e análise Markdown.
HTML fornecido pelo agente não é executado e imagens da análise não são
carregadas. Playwright imprime em A4; falhas da Groq, do Prefect, do navegador
ou do mapa impedem a entrega do PDF. A execução é síncrona. O relatório deve
ser revisado e não é laudo pericial nem previsão de produtividade municipal.

## Configuração relevante

| Variável | Uso |
|---|---|
| `CALANGO_DB` | Caminho do SQLite na execução local do painel. |
| `OPENMETEO_API_URL` | Endereço da API climática acessível ao painel. |
| `DASH_HOST`, `DASH_PORT` | Interface e porta do Dash; o padrão local é `127.0.0.1:8050`. |
| `GROQ_API_KEY` ou `GROQ_API` | Credencial da Groq; não registrar o valor no repositório. |
| `GROQ_MODEL` | Modelo Groq opcional; se vazio, usa o padrão da aplicação. |
| `LANGSMITH_TRACING` | Ativa o rastreamento completo somente com `true`; padrão `false`. |
| `LANGSMITH_API_KEY` | Chave necessária quando o rastreamento estiver ativado. |
| `LANGSMITH_PROJECT` | Projeto LangSmith; padrão `calango-agro`. |
| `PREFECT_API_URL` | Endereço do servidor Prefect, necessário para gerar PDF. |

O Compose do painel define seus próprios endereços internos e publica o Dash
apenas em `127.0.0.1:8051`. Para configuração, falhas e operação, consulte o
[guia do usuário](guia_do_usuario.md).
