# pytest-cov

## O que é e para que serve

pytest-cov integra o medidor de cobertura coverage.py ao pytest. Ele mostra
quais linhas foram executadas, não garante que os resultados sejam corretos.

## Funcionalidades

`--cov` habilita a medição; `--cov-report=term-missing` lista linhas ausentes e
`--cov-report=html:htmlcov` grava um relatório navegável.

## Exemplo didático e uso no projeto

Na raiz do projeto:

```powershell
uv run task coverage-headless
```

O comando executa os testes configurados, gera `htmlcov` e usa Playwright em
modo headless para abrir o relatório. Gera arquivos de cobertura na área de
trabalho; o Chromium deve estar instalado.

Trecho de `scripts/coverage_report.py`, dentro da lista de argumentos:

```python
"--cov",
"--cov-report=term-missing",
"--cov-report=html:htmlcov",
```

Consulte `[tool.coverage.run]` em `pyproject.toml` para módulos incluídos e
arquivos de teste omitidos da medição.

Uma execução isolada de 15/12/2026 sobre os dois testes de
`scripts/test_coverage_report.py` mediu **57% de linhas** em
`scripts/coverage_report.py`; não é a cobertura da suíte inteira. Veja o
[comando reproduzível, a tabela e sua interpretação](../testes.md#pytest-cov-medir-e-interpretar-cobertura)
e o [código comentado do script de automação](../testes.md#script-de-cobertura-e-navegador).
