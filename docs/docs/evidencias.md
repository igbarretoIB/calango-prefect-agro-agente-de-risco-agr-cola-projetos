# Evidências do projeto atual

Este registro diferencia testes automatizados, verificações de serviços e
imagens ilustrativas. Uma execução anterior não garante o estado atual do
ambiente; repita as verificações quando necessário.

## Execução da suíte com cobertura

Em **14/12/2026**, no Windows com Python 3.12.4, na raiz do projeto, foi
executada a suíte configurada no `pyproject.toml`. O Prefect usou um servidor
temporário local e um diretório próprio na pasta da sessão; a cobertura foi
gravada separadamente, sem sobrescrever o arquivo ou HTML do projeto.
Comandos equivalentes em PowerShell, substituindo os caminhos por diretórios
isolados:

```powershell
$env:PREFECT_API_URL = ''
$env:PREFECT_HOME = 'C:\caminho\isolado\prefect'
$env:PREFECT_SERVER_ANALYTICS_ENABLED = 'false'
$env:COVERAGE_FILE = 'C:\caminho\isolado\coverage-calango'
uv run --no-sync pytest -q --cov --cov-report=term
```

Resultado observado:

```text
TOTAL  1633  422  74%
97 passed, 2 warnings, 3 subtests passed in 46.11s
```

A cobertura é de linhas dos módulos configurados, não de todos os arquivos do
repositório. O resumo detalhado exibiu, por exemplo, 86% em `dashboard/app.py`
e 54% em `flows/clima.py`. Não foi gerado HTML nessa execução. Os dois avisos
foram de depreciação de dependências. Logs de erro e o estado Prefect `Failed`
corresponderam a cenários simulados esperados; houve também aviso de conexão
ao endpoint local de teste do LangSmith.

O resultado comprova as asserções daquela execução, não uma integração real
com Groq, fornecedores meteorológicos ou servidor Prefect de produção.
Mocks, dados sintéticos e servidor temporário foram usados em partes da suíte.

## Verificações Docker

O registro de **14/12/2026** em
[Verificações Docker observadas](verificacao_docker.md) apresenta comandos,
saídas e limites para serviços, API, banco, Chromium e conectividade.
Inclui testes pontuais daquela data, que não devem ser confundidos com a
contagem da suíte completa acima. Escala, execução da Automation e chat real
não foram verificados naquele roteiro compartilhado.

## Capturas dos componentes

- O [guia ilustrado do painel](guia_do_usuario.md#11-painel-agroclimatico-local)
  mostra cadastro, filtros, indicadores, alertas, mapas, chat e relatório.
  As imagens orientam o uso; não substituem teste automatizado ou validação
  dos dados atuais.
- O [guia ilustrado do Prefect](guia_prefect.md) mostra fluxos, execuções,
  workers e configurações em **servidor isolado com dados fictícios**. Não
  comprova o estado do servidor real nem pagamentos.

Para novos testes de integração, concorrência ou escala, siga o
[roteiro operacional](operacao_testes.md) em ambiente isolado e registre
comandos, data, resultados e limitações.
