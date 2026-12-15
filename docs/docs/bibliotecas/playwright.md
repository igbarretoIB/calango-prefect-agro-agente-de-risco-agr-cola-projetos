# Playwright

## O que é e para que serve

Playwright automatiza navegadores. No Calango, Chromium renderiza o relatório
PDF do painel e abre o relatório HTML de cobertura.

## Funcionalidades

`sync_playwright()` cria o ambiente, `chromium.launch` inicia o navegador,
`new_page` abre uma página e `page.pdf` imprime o resultado.

## Exemplo didático

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True)
    try:
        page = browser.new_page()
        page.set_content("<h1>Exemplo local</h1>")
        print(page.title())
        print(page.locator("h1").inner_text())
    finally:
        browser.close()
```

Exige o navegador Chromium instalado separadamente. A primeira linha exibida
é vazia (sem título); a segunda é `Exemplo local`. Não acessa rede.

## No projeto

Trecho de `scripts/coverage_report.py`:

```python
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=args.headless)
```

O script executa pytest primeiro e só abre um relatório após sucesso. No PDF,
o projeto também aguarda o desenho dos gráficos e fecha o navegador em `finally`.
