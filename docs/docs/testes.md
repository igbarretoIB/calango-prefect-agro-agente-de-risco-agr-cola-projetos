# Testes automatizados

Os testes cobrem componentes do projeto atual: base e cadastro, seguro e
indicadores, painel, agente, API climática, flows Prefect e gerador de PDF de
documentação. O escopo e as opções estão em `pyproject.toml`.

## Executar

Na raiz do projeto, após configurar o ambiente com `uv sync`:

```powershell
uv run task test
uv run task lint
uv run task coverage-headless
```

O último comando executa os testes, gera `htmlcov\index.html` e abre o
resultado com Chromium headless. Para abri-lo em janela, use
`uv run task coverage`; pode ser necessário instalar o navegador com
`uv run playwright install chromium`. A cobertura usa as configurações de
`[tool.coverage.run]`, incluindo as exclusões de arquivos de teste.

Para executar uma seleção, por exemplo:

```powershell
uv run pytest -q src\test_carteira_risco.py dashboard\test_app.py
```

Alguns testes executam flows em um servidor Prefect temporário. Em ambiente
compartilhado, desconfigure `PREFECT_API_URL` e use um `PREFECT_HOME` isolado,
sem dados ou credenciais de produção. Confira os comandos e o escopo da
[execução observada](evidencias.md#execucao-da-suite-com-cobertura).

## Ferramentas e suas responsabilidades

| Ferramenta | O que faz no projeto | Referência |
|---|---|---|
| pytest | Descobre testes, executa verificações e apresenta falhas. | [pytest](bibliotecas/pytest.md) |
| pytest-cov | Integra o coverage.py ao pytest para medir linhas executadas e gerar relatórios. | [pytest-cov](bibliotecas/pytest-cov.md) |
| taskipy | Executa comandos nomeados definidos no `pyproject.toml`. | [taskipy](bibliotecas/taskipy.md) |
| Ruff | Verifica regras de código e docstrings e confere a formatação. | [Ruff](bibliotecas/ruff.md) |
| Playwright | Abre o HTML de cobertura no Chromium, com ou sem janela. | [Playwright](bibliotecas/playwright.md) |

O `uv` executa as ferramentas do ambiente do projeto. Os exemplos abaixo
usam `--no-sync` para não instalar pacotes durante a execução; prepare o
ambiente antes com `uv sync` se necessário. Rode os comandos na raiz do
projeto, em PowerShell.

!!! warning "Escolha o escopo antes de executar"
    `uv run task test` e as tarefas de cobertura executam a suíte configurada
    inteira, não somente os exemplos abaixo. Alguns testes usam Chromium ou
    Prefect e podem criar arquivos e processos temporários. Em ambiente
    compartilhado, confira os testes e isole serviços antes de executá-los.
    Não é necessário iniciar ou reiniciar containers para os exemplos
    isolados desta página.

## pytest: escrever e executar testes

Em `pyproject.toml`, `testpaths` define os diretórios da suíte, `pythonpath`
inclui a raiz e o worker, e `addopts = "-s"` permite a saída padrão dos
testes. Um teste é uma função cujo nome começa com `test_`; `assert` verifica
o resultado. O pytest também reconhece classes e arquivos de teste conforme
suas regras de coleta.

### Exemplo de limites com parametrização

Trecho real de `src/test_carteira_risco.py`:

```python
@pytest.mark.parametrize(
    ("valor", "esperado"),
    [(27, "Normal"), (27.01, "Alerta"), (35, "Alerta"), (35.01, "Crítico")],
)
def test_temperatura_nos_limites(valor, esperado):
    """Classifica inclusive os extremos escolhidos."""
    assert classificar_temperatura(valor, 35) == esperado
```

O decorador gera quatro casos independentes; cada par é passado à função e
comparado com o resultado. Para executar somente esse teste:

```powershell
uv run --no-sync pytest -q src\test_carteira_risco.py::test_temperatura_nos_limites
```

Saída observada em 15/12/2026, resumida:

```text
....
4 passed, 1 warning in 0.63s
```

Cada ponto representa um caso aprovado. O aviso observado veio do plugin de
testes do Dash; tempos e avisos podem mudar. Uma falha mostra o `assert` e as
diferenças; o processo retorna código diferente de zero.

### Exemplo com fixtures e erro esperado

Trecho real de `scripts/test_coverage_report.py`:

```python
def test_missing_report_is_an_error(monkeypatch, tmp_path):
    """Informa a ausencia do HTML apos uma execucao bem-sucedida.

    Args:
        monkeypatch: Fixture para substituir dependencias externas.
        tmp_path: Diretorio temporario para o teste.
    """
    import pytest

    monkeypatch.setattr(coverage_report.sys, "argv", ["coverage_report.py"])
    monkeypatch.setattr(
        coverage_report.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0),
    )
    monkeypatch.setattr(coverage_report, "REPORT", tmp_path / "ausente.html")
    with pytest.raises(FileNotFoundError):
        coverage_report.main()
```

Nesse arquivo, `coverage_report` e `SimpleNamespace` são importados no início.
`monkeypatch` substitui argumentos, subprocesso e caminho apenas durante o
teste; `tmp_path` fornece diretório temporário. O subprocesso simulado indica
sucesso, mas o relatório não existe: `pytest.raises` exige a exceção esperada.
Esse caso não inicia outro pytest nem abre navegador.

```powershell
uv run --no-sync pytest -q scripts\test_coverage_report.py
```

Saída observada, resumida:

```text
..
2 passed, 1 warning in 0.18s
```

O outro teste do arquivo simula uma falha do pytest e verifica que o script
não tenta abrir um relatório antigo.

## pytest-cov: medir e interpretar cobertura

O pytest-cov usa coverage.py para observar quais linhas de código foram
executadas. `--cov` habilita a medição; `term-missing` lista linhas não
executadas e o relatório HTML permite examiná-las por arquivo. Cobertura
mede execução, **não** garante correção, qualidade dos dados ou testes de
integração reais.

Exemplo isolado, que preserva os arquivos de cobertura do projeto ao usar
um diretório temporário novo:

```powershell
$dir = Join-Path $env:TEMP ("calango-cobertura-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $dir | Out-Null
$anterior = [Environment]::GetEnvironmentVariable("COVERAGE_FILE", "Process")
$env:COVERAGE_FILE = Join-Path $dir ".coverage"
try {
    uv run --no-sync pytest -q scripts\test_coverage_report.py `
        --cov=scripts.coverage_report --cov-report=term-missing `
        "--cov-report=html:$dir\htmlcov"
} finally {
    [Environment]::SetEnvironmentVariable("COVERAGE_FILE", $anterior, "Process")
}
```

Abra `htmlcov\index.html` dentro do diretório exibido em `$dir`. A medição
seleciona somente `scripts.coverage_report`, substituindo para este comando
o conjunto de fontes padrão da configuração.

Saída observada em 15/12/2026, com caminho temporário omitido:

```text
Name                         Stmts   Miss  Cover   Missing
----------------------------------------------------------
scripts\coverage_report.py      30     13    57%   44-56, 60
----------------------------------------------------------
TOTAL                           30     13    57%
Coverage HTML written to dir <diretório temporário>\htmlcov
2 passed, 1 warning in 0.65s
```

`Stmts` são linhas executáveis consideradas; `Miss`, as não executadas;
`Cover`, o percentual de linhas executadas; `Missing`, suas posições. Os
57% referem-se **somente a esse arquivo e a esses dois testes**, não à suíte
inteira. A configuração atual usa cobertura de linhas, sem medição de
branches e sem limiar mínimo definido. Ao executar a suíte completa,
`[tool.coverage.run]` define fontes e omite arquivos de teste.

## Script de cobertura e navegador

O arquivo `scripts/coverage_report.py` automatiza a suíte configurada, gera
o HTML e o abre pelo Playwright. Código atual:

```python
"""Executa testes com cobertura e abre o relatorio HTML no Playwright."""

import argparse
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "htmlcov" / "index.html"


def main() -> int:
    """Gera o relatorio e o abre ate o usuario fechar a janela.

    Returns:
        Codigo de saida do pytest, ou zero apos abrir o relatorio.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Valida o relatorio sem exibir a janela do navegador.",
    )
    args = parser.parse_args()
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "--cov",
            "--cov-report=term-missing",
            "--cov-report=html:htmlcov",
        ],
        cwd=ROOT,
        check=False,
    )
    if result.returncode:
        return result.returncode
    if not REPORT.is_file():
        raise FileNotFoundError(f"Relatorio de cobertura nao encontrado: {REPORT}")

    print(f"Relatorio: {REPORT}", flush=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=args.headless)
        try:
            page = browser.new_page()
            page.goto(REPORT.as_uri(), wait_until="load")
            print(f"Pagina carregada: {page.title()}", flush=True)
            if not args.headless:
                print("Feche a janela do navegador para encerrar.", flush=True)
                page.wait_for_event("close", timeout=0)
        finally:
            browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

1. `argparse` lê `--headless`; `sys.executable -m pytest` usa o Python do
   processo atual e `cwd=ROOT` executa na raiz do projeto.
2. `--cov` aplica as fontes configuradas; os dois `--cov-report` geram
   relatório no terminal e em `htmlcov`. Esses arquivos e os dados de
   cobertura podem ser substituídos por uma nova execução.
3. Se o pytest falhar, o script retorna seu código e não abre HTML antigo.
   Se o arquivo estiver ausente, sinaliza `FileNotFoundError`.
4. Após sucesso, Chromium abre o arquivo local. Com `--headless`, o
   navegador é fechado após o carregamento; sem a opção, aguarda fechar a
   página. O bloco `finally` fecha o navegador mesmo em erro.

Comandos equivalentes às tarefas automatizadas:

```powershell
uv run --no-sync python scripts\coverage_report.py --headless
uv run --no-sync task coverage-headless
# Para exibir a janela:
uv run --no-sync task coverage
```

Após os resultados do pytest, o script imprime linhas neste formato:

```text
Relatorio: <raiz-do-projeto>\htmlcov\index.html
Pagina carregada: Coverage report
```

O caminho é ilustrativo. Em 15/12/2026, a abertura **separada** do relatório
isolado acima pelo Chromium headless retornou `Pagina carregada: Coverage
report`; isso não foi uma execução da suíte completa nem da tarefa
`coverage-headless`. O navegador precisa estar instalado; consulte
[Playwright](bibliotecas/playwright.md).

## taskipy: automatizar os comandos

Trecho de `[tool.taskipy.tasks]` em `pyproject.toml`:

```toml
test = "pytest"
coverage = "python scripts/coverage_report.py"
coverage-headless = "python scripts/coverage_report.py --headless"
lint = "ruff check src scripts dashboard agente"
format-check = "ruff format --check src scripts dashboard agente"
```

Liste as tarefas sem executá-las com `uv run --no-sync task --list`. O
taskipy também encaminha argumentos ao comando: para executar somente os
dois testes de cobertura apresentados acima:

```powershell
uv run --no-sync task test -q scripts\test_coverage_report.py
```

Saída observada, resumida:

```text
..
2 passed, 1 warning in 0.19s
```

Sem os argumentos, `task test` executa todos os diretórios de `testpaths`.
As tarefas de cobertura executam o script completo descrito acima. Não
confunda a tarefa `dataset` com teste: ela altera a base analítica.

## Ruff: regras e formatação

O Ruff é um linter e formatador; ele não substitui pytest. Configuração real:

```toml
[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "D", "D417"]

[tool.ruff.lint.pydocstyle]
convention = "google"
```

As regras selecionadas incluem verificações de imports, sintaxe, erros
estáticos e docstrings. `D` e `D417`, com a convenção Google, verificam
estrutura e documentação de argumentos aplicáveis; não comprovam que o
conteúdo descreve corretamente o comportamento.

```powershell
uv run --no-sync task lint
uv run --no-sync task format-check
```

Saídas observadas em 15/12/2026:

```text
All checks passed!
32 files already formatted
```

`lint` executa `ruff check` nos quatro diretórios configurados;
`format-check` executa `ruff format --check` nos mesmos diretórios sem
modificar arquivos. A contagem pode mudar. Uma falha retorna código diferente
de zero e descreve os problemas; não significa necessariamente falha dos
testes funcionais.

## Comportamentos exercitados

| Área | Exemplos de verificação |
|---|---|
| Cadastro e carteira | Registro por município e cultura, limites e persistência. |
| Painel e risco | Filtros, alertas, erros de serviços e disponibilidade de chat e relatório. |
| Agente | Construção de contexto e tratamento de erros com integrações simuladas. |
| API e flows | Contrato meteorológico, regras de falha, decisões e snapshots. |
| PDF e ferramentas | Geração e conteúdo testados conforme cada módulo de teste. |

Os testes usam dados sintéticos e mocks em várias integrações. Não demonstram
autenticação ou disponibilidade dos provedores, execução real de deployments,
precisão agronômica nem capacidade de carga. Para validações operacionais,
consulte o [roteiro](operacao_testes.md); para resultados com data e limitações,
consulte [Evidências](evidencias.md).
