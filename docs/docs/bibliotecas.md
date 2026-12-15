# Bibliotecas e ferramentas

O manifesto principal é `pyproject.toml`; `uv.lock` registra a resolução
reproduzível. A documentação e o worker Prefect têm arquivos de requisitos
próprios. Versões exatas instaladas devem ser consultadas no lockfile ou na
imagem correspondente; faixas abaixo descrevem os manifestos, não uma
garantia de compatibilidade com qualquer versão fora deles.

As páginas individuais abaixo cobrem dependências diretas dos manifestos,
bibliotecas externas importadas diretamente mesmo quando transitivas e
`sqlite3`. Outros módulos da biblioteca padrão são citados onde utilizados;
dependências transitivas não importadas diretamente não recebem página própria.
Os exemplos são didáticos e os trechos de código do projeto são identificados
separadamente; alguns requerem serviços, navegador ou rede.

### Guias individuais

- **Interface:** [Dash](bibliotecas/dash.md), [dash-iconify](bibliotecas/dash-iconify.md),
  [Plotly](bibliotecas/plotly.md), [Folium](bibliotecas/folium.md) e
  [Branca](bibliotecas/branca.md).
- **Dados e geografia:** [geobr](bibliotecas/geobr.md),
  [GeoPandas](bibliotecas/geopandas.md), [pyproj](bibliotecas/pyproj.md),
  [Shapely](bibliotecas/shapely.md), [openpyxl](bibliotecas/openpyxl.md) e
  [sqlite3](bibliotecas/sqlite3.md).
- **Comunicação e configuração:** [Requests](bibliotecas/requests.md),
  [HTTPX](bibliotecas/httpx.md), [ItsDangerous](bibliotecas/itsdangerous.md),
  [python-dotenv](bibliotecas/python-dotenv.md) e [Pydantic](bibliotecas/pydantic.md).
- **Agente e execução:** [LangChain](bibliotecas/langchain.md),
  [LangChain Core](bibliotecas/langchain-core.md),
  [langchain-groq](bibliotecas/langchain-groq.md), [Groq](bibliotecas/groq.md),
  [LangSmith](bibliotecas/langsmith.md), [Prefect](bibliotecas/prefect.md),
  [FastAPI](bibliotecas/fastapi.md) e [Uvicorn](bibliotecas/uvicorn.md).
- **Relatórios e desenvolvimento:** [Playwright](bibliotecas/playwright.md),
  [Python-Markdown](bibliotecas/markdown.md), [pypdf](bibliotecas/pypdf.md),
  [pytest](bibliotecas/pytest.md), [pytest-cov](bibliotecas/pytest-cov.md),
  [Ruff](bibliotecas/ruff.md), [taskipy](bibliotecas/taskipy.md) e
  [uv](bibliotecas/uv.md).
- **Documentação:** [MkDocs](bibliotecas/mkdocs.md),
  [MkDocs Material](bibliotecas/mkdocs-material.md),
  [MkDocs GLightbox](bibliotecas/mkdocs-glightbox.md),
  [mkdocstrings](bibliotecas/mkdocstrings.md) e
  [PyMdown Extensions](bibliotecas/pymdown-extensions.md).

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
| LangSmith | Rastreamento opcional das conversas e análise, com evento operacional de PDF; desativado por padrão. | `agente/chat.py`, `agente/rastreamento.py` |
| Prefect | Executa os fluxos de cadastro e relatório e os flows de coleta e processamento. | `dashboard/fluxo_cadastro.py`, `dashboard/fluxo_relatorio.py`, `prefect/prefect-workers/flows/` |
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
| MkDocs Material, GLightbox, mkdocstrings e pymdown-extensions | Site, navegação, imagens ampliáveis e referência de docstrings; requisitos em `docs/requirements.txt`. |
| Docker e Compose | Imagens e execução dos serviços isolados. |

Consulte [Testes](testes.md) para os comandos e [Código e docstrings](codigo.md)
para assinaturas e implementação dos módulos.
