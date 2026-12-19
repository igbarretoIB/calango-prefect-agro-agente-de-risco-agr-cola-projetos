# Playwright

## O que é e para que serve

Playwright automatiza navegadores. No Calango, Chromium renderiza o relatório
PDF do painel e abre o relatório HTML de cobertura.

## Funcionalidades

`sync_playwright()` cria o ambiente, `chromium.launch` inicia o navegador,
`new_page` abre uma página e `page.pdf` imprime o resultado.
`locator` consulta elementos usando seletores; `goto` navega a um endereço,
`wait_for_load_state` aguarda uma condição de carregamento e `screenshot`
captura a página. Em testes de interface, prefira esperar por uma condição
observável em vez de pausas fixas.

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
    page = browser.new_page()
    page.goto(REPORT.as_uri(), wait_until="load")
    print(f"Pagina carregada: {page.title()}", flush=True)
```

Esse é o fluxo real do script: ele executa pytest com subprocesso antes deste
bloco e só abre o HTML se os testes passarem e o arquivo existir. `REPORT` é
convertido em URI local, o navegador aguarda o carregamento e imprime o título
para confirmar a abertura. No PDF, o projeto também aguarda o desenho dos
gráficos e fecha o navegador em `finally`.

Para inspecionar um elemento sem acessar rede, o exemplo local acima usa
`page.locator("h1").inner_text()`. Em produção, sempre feche o navegador em
`finally` ou use os gerenciadores de contexto do Playwright para liberar os
processos mesmo se a renderização falhar.

## APIs principais e retorno

| API | Para que serve |
|---|---|
| `sync_playwright()` | Inicia o runtime síncrono dos browsers. |
| `chromium.launch(headless=...)` | Cria o processo Chromium. |
| `browser.new_page()` | Abre uma aba isolada para renderização ou teste. |
| `page.set_content(...)` / `page.goto(...)` | Carrega HTML em memória ou navega a um endereço. |
| `page.locator(...).inner_text()` | Localiza elemento e lê o texto visível. |
| `page.wait_for_function(...)` | Aguarda uma condição observável do JavaScript. |
| `page.pdf(...)` / `page.screenshot(...)` | Produz bytes de impressão PDF ou imagem. |
| `browser.close()` | Fecha recursos do navegador e processos relacionados. |

O exemplo didático imprime uma linha vazia para o título e depois
`Exemplo local`. No PDF do painel, `page.pdf` retorna bytes; no script de
coverage, `page.goto(REPORT.as_uri())` carrega um HTML local. Chromium precisa
estar instalado para as duas saídas.

## Locators, ações e expectativas

`page.get_by_role`, `get_by_label` e `get_by_text` localizam elementos por
semântica; `locator(selector)` aceita CSS e outros seletores. `click`,
`fill` e `check` executam ações; `expect(locator).to_have_text(...)` aguarda
uma condição com retry automático. Prefira seletores acessíveis a pausas
fixas e evite depender de classes CSS internas.

```python
from playwright.sync_api import expect, sync_playwright

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    try:
        page = browser.new_page()
        page.set_content(
            '<label for="cidade">Cidade</label>'
            '<input id="cidade"><button>Consultar</button>'
        )
        page.get_by_label("Cidade").fill("Campinas")
        page.get_by_role("button", name="Consultar").click()
        expect(page.get_by_label("Cidade")).to_have_value("Campinas")
        print(page.get_by_label("Cidade").input_value())
    finally:
        browser.close()
```

```text
Campinas
```

O HTML está em memória, sem rede. `expect` aguarda a condição e gera falha
descritiva quando não é satisfeita. Feche browser/context mesmo em caso de
exceção.

### Contextos, downloads, screenshots e PDF

`browser.new_context()` isola cookies e armazenamento; `context.new_page()`
cria página dentro daquele contexto. `page.expect_download()` observa
download e `download.save_as(...)` grava o arquivo; `page.screenshot(...)`
captura a tela; `page.pdf(...)` imprime PDF em Chromium headless. As opções
de PDF incluem tamanho de papel, margens, cabeçalhos e fundos.

```python
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    try:
        pagina = browser.new_page()
        pagina.set_content("<h1>Relatório demonstrativo</h1>")
        pdf = pagina.pdf(format="A4", print_background=True)
        print(pdf[:5], len(pdf) > 0)
    finally:
        browser.close()
```

```text
b'%PDF-' True
```

O PDF é produzido em memória e não enviado a serviço externo. No módulo do
Calango, os gráficos Plotly precisam terminar de renderizar antes da impressão;
aguarde uma condição da página e feche Chromium em `finally`.

### Navegação, espera e diagnóstico

`page.goto(url, wait_until=...)` navega; `wait_for_load_state` aguarda estados
de documento; `wait_for_function` aguarda condição JavaScript; `page.on(...)`
registra eventos como `console` e `pageerror`. `page.title()` e
`page.locator(...).inner_text()` ajudam em diagnósticos. Erros de navegação,
browser ausente e timeout devem ser expostos como falha, não como PDF válido
vazio.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Playwright: visão de API

Automatiza Chromium/Firefox/WebKit.

Prefira expectativas em vez de `sleep`. `page.pdf()` imprime HTML em PDF. O navegador deve ser instalado. Feche contextos em `finally`.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O relatório usa Chromium headless e o script de coverage abre o HTML local.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `sync_playwright` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `async_playwright` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `chromium.launch` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Browser` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BrowserContext` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Page` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `goto` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `set_content` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `locator` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_by_role` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fill` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `click` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `wait_for_function` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `expect` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `screenshot` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pdf` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `close` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True)
 page=browser.new_page(); page.set_content("<h1>Exemplo</h1>")
 print(page.locator("h1").inner_text())
 browser.close()

```

Saída esperada:

```text
Exemplo
```

## Composição recomendada

- Instancie o objeto principal antes de chamar operações dependentes.
- Use parâmetros explícitos e tipos válidos.
- Para rede, configure timeout e exceções específicas.
- Para arquivos, feche recursos em `finally` ou gerenciadores de contexto.
- Para dados externos, valide o schema mesmo com status HTTP positivo.
- Para dados sensíveis, evite logar credenciais, payload integral ou segredo.

## Erros comuns e diagnóstico

| Sintoma | Causa provável | Verificação |
|---|---|---|
| Objeto vazio ou `None` | Falha de configuração, arquivo, CRS ou entrada ausente | Validar entrada antes da chamada |
| Exceção de conexão | Serviço/host/navegador indisponível | Configurar timeout e transporte local |
| Resultado incompatível | Mudança de versão ou schema externo | Conferir lockfile e contrato |
| Erro ocorre sem efeito visível | Callback ou processo não propagou estado | Registrar fase e limpar estado antigo |
| Resultado parecer correto mas não ser válido | Cobertura não prova semântica nem precisão | Executar assertion e teste de limite |

## Versão instalada

```python
from importlib.metadata import version

print(version("playwright"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
