"""Testes para a execucao dos testes e abertura do relatorio."""

from types import SimpleNamespace

from scripts import coverage_report


def test_failed_pytest_does_not_open_stale_report(monkeypatch):
    """Propaga falhas do pytest sem abrir um relatorio antigo.

    Args:
        monkeypatch: Fixture para substituir dependencias externas.
    """
    monkeypatch.setattr(coverage_report.sys, "argv", ["coverage_report.py"])
    monkeypatch.setattr(
        coverage_report.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1),
    )

    def unexpected_browser():
        raise AssertionError("O navegador nao deve abrir apos falha dos testes.")

    monkeypatch.setattr(coverage_report, "sync_playwright", unexpected_browser)
    assert coverage_report.main() == 1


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
