"""Testes de regressão do gerador de relatórios PDF."""

import unittest

from pdf.generate_report_pdf import markdown_to_html


class ReportCoverTests(unittest.TestCase):
    """Verifica capa, marcas institucionais e separação do conteúdo."""

    def test_title_becomes_cover_and_uses_calango_agro_assets(self):
        """Usa os logos corretos e remove metadados do título do corpo."""
        markdown = (
            "**Projeto:** Projeto de Teste\n"
            "**Autor:** Teste da Capa\n"
            "**Data:** 13/12/2026\n\n"
            "# Relatório de Teste\n\n"
            "## 1. Introdução\n\n"
            "Conteúdo do relatório."
        )

        html, headings = markdown_to_html(markdown, "file:///project/", {})

        self.assertIn("logo_calango_agro.png", html)
        self.assertIn("Bras%C3%A3o_PUC_Minas.png", html)
        self.assertNotIn("calango_investimentos.png", html)
        self.assertNotIn("Projeto de Teste", html)
        self.assertIn("Teste da Capa", html)
        self.assertIn("13/12/2026", html)
        self.assertEqual(html.count("Relatório de Teste"), 1)
        self.assertEqual([heading.title for heading in headings], ["1. Introdução"])


if __name__ == "__main__":
    unittest.main()
