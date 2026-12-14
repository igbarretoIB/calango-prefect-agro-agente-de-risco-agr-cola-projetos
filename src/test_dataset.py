"""Testes de importacao e integridade das fontes."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from openpyxl import Workbook

from src.dataset import optional_number, productivity_rows, rebuild_database, yield_unit


class DatasetTests(unittest.TestCase):
    """Verifica a leitura dos dados e a integridade da base."""

    def test_missing_and_invalid_values(self):
        """Distingue valores ausentes, zeros e unidades especiais."""
        for value in (None, "", "..", "...", "X"):
            self.assertIsNone(optional_number(value))
        self.assertEqual(optional_number(0), 0)
        self.assertEqual(optional_number("-"), 0)
        for value in ("invalido", float("nan"), True):
            with self.assertRaises(ValueError):
                optional_number(value)
        self.assertEqual(yield_unit("Abacaxi*"), "frutos/ha")
        with self.assertRaises(ValueError):
            yield_unit("Desconhecido*")

    def test_both_spreadsheet_layouts(self):
        """Importa os dois formatos de planilha encontrados nas fontes."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for year in (2023, 2024):
                workbook = Workbook()
                sheet = workbook.active
                sheet.append(["Tabela"])
                if year == 2024:
                    sheet.append(["Ano - 2024"])
                    sheet.append(["Produto das lavouras temporárias - Soja (em grão)"])
                else:
                    sheet.append(
                        ["Brasil, Grande Região e Unidade da Federação - Minas Gerais"]
                    )
                    sheet.append(["Ano - 2023"])
                sheet.append(["Cabecalho"])
                sheet.append(["Unidades"])
                if year == 2024:
                    sheet.append(["    Minas Gerais", 1, 1, 1, 3000])
                    sheet.append(["    Bahia", 1, 1, 1, "..."])
                else:
                    sheet.append(["Soja (em grão)", 1, 1, 1, 3000])
                    sheet.append(["Milho", 1, 1, 1, "..."])
                path = root / f"{year}.xlsx"
                workbook.save(path)
                rows = list(productivity_rows(path, year))
                self.assertEqual(rows[0], (year, "MG", "Soja (em grão)", 3000, "kg/ha"))
                self.assertIsNone(rows[1][3])

    def test_failed_rebuild_keeps_previous_data(self):
        """Preserva os dados existentes quando a importacao falha."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / "data.sqlite"
            with closing(sqlite3.connect(database)) as connection:
                from src.dataset import create_schema

                create_schema(connection)
                connection.execute(
                    "INSERT INTO municipios_referencia VALUES (1, 'Cidade', 'MG', 1975, 2024, 'fonte')"
                )
                connection.commit()
            with self.assertRaises(FileNotFoundError):
                rebuild_database(database, root / "ausente.csv", root)
            with closing(sqlite3.connect(database)) as connection:
                self.assertEqual(
                    connection.execute(
                        "SELECT nome FROM municipios_referencia"
                    ).fetchone(),
                    ("Cidade",),
                )


if __name__ == "__main__":
    unittest.main()
