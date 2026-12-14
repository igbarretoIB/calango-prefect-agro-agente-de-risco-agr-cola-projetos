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
