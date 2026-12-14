# Bibliotecas e ferramentas

O manifesto principal é `pyproject.toml`; `uv.lock` registra a resolução
reproduzível. A documentação e o worker anterior têm arquivos de requisitos
próprios. Versões exatas instaladas devem ser consultadas no lockfile ou na
imagem correspondente; faixas abaixo descrevem os manifestos, não uma
garantia de compatibilidade com qualquer versão fora deles.

## Aplicação e dados

| Biblioteca | Papel no projeto | Onde procurar |
|---|---|---|
| Dash | Layout, filtros, callbacks, estado no navegador e download. | `dashboard/app.py` |
| Plotly | Gráficos de clima, vento, rendimento e mapa de ruas. | `dashboard/app.py`, `dashboard/relatorio.py` |
| dash-iconify | Ícones dos componentes Dash. | `dashboard/app.py` |
| Folium e Branca | Mapa HTML do mosaico histórico NASA e controle de centralização. | `dashboard/app.py` |
| geobr | Malha municipal simplificada de 2020 para cadastro e mapa. | `src/municipios.py` |
| Shapely | Verificação e representação dos polígonos e multipolígonos. | `src/municipios.py`, `dashboard/app.py` |
| openpyxl | Leitura das planilhas de rendimento estadual. | `src/dataset.py` |
| requests e HTTPX | Comunicação HTTP; requests consulta a API climática, HTTPX também aparece nas integrações e testes. | `dashboard/servicos.py`, `agente/test_chat.py` |
| itsdangerous | Assinatura do recorte usado para gerar o relatório. | `dashboard/app.py` |
| python-dotenv | Leitura da configuração local ao iniciar o painel. | `dashboard/app.py` |
| Markdown | Conversão da análise em HTML para o relatório do painel. | `dashboard/relatorio.py` |

O SQLite é acessado pelo módulo `sqlite3` da biblioteca padrão do Python, sem
servidor separado. `pathlib`, `datetime`, `zoneinfo`, `csv` e `json` também
são módulos padrão usados no processamento.

## Agente, orquestração e relatórios

| Biblioteca | Papel no projeto | Onde procurar |
|---|---|---|
| LangChain e langchain-groq | Criam o agente, o cliente Groq e a ferramenta de consulta do contexto selecionado. | `agente/chat.py` |
| Prefect | Executa o fluxo do relatório e os flows anteriores de coleta e processamento. | `dashboard/fluxo_relatorio.py`, `prefect/prefect-workers/flows/` |
| Playwright e Chromium | Imprimem o relatório do painel e abrem o relatório de cobertura. | `dashboard/relatorio.py`, `scripts/coverage_report.py` |
| FastAPI e Uvicorn | Implementam e servem a API Open-Meteo. | `prefect/prefect-workers/api/app.py`, `prefect/prefect-workers/requirements.txt` |

O Prefect está fixado em `3.7.6` no manifesto principal. A API e o worker
usam também `prefect/prefect-workers/requirements.txt`; o Prefect do worker
vem da imagem base. O gerador de PDF da documentação em
`pdf/generate_report_pdf.py` é separado do relatório agroclimático do painel.

## Desenvolvimento e documentação

| Ferramenta | Uso |
|---|---|
| uv | Sincronização do ambiente e execução das tarefas definidas no projeto. |
| pytest e pytest-cov | Testes e cobertura configurados em `pyproject.toml`. |
| pypdf | Leitura e verificação de PDFs nos testes e ferramentas de documentação. |
| Ruff | Lint e verificação de formatação; docstrings seguem a convenção Google. |
| taskipy | Atalhos como `task test`, `task lint` e `task coverage-headless`. |
| MkDocs Material, mkdocstrings e pymdown-extensions | Site, navegação e referência derivada de docstrings; requisitos em `docs/requirements.txt`. |
| Docker e Compose | Imagens e execução dos serviços isolados. |

Consulte [Testes](testes.md) para os comandos e [Código e docstrings](codigo.md)
para assinaturas e implementação dos módulos.
