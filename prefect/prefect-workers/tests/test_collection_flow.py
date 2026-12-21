"""Testes do comportamento de falha e persistência da coleta."""

import unittest
from unittest.mock import Mock, patch

from flows.clima import coletar_dados_climaticos


def municipality(name: str) -> dict[str, object]:
    """Cria um registro mínimo de município para os testes do flow.

    Args:
        name: Nome usado para identificar o município de teste.

    Returns:
        Registro com nome e coordenadas de teste.
    """
    return {"municipio": name, "latitude": 0.0, "longitude": 0.0}


def successful_result(name: str) -> dict[str, object]:
    """Cria o resultado meteorológico mínimo de uma consulta bem-sucedida.

    Args:
        name: Nome do município associado ao resultado.

    Returns:
        Registro mínimo aceito pelo flow de coleta.
    """
    return {
        "municipio": name,
        "rainfall_last_30d_mm": 80.0,
        "rainfall_next_7d_mm": 2.0,
        "suspeito": False,
    }


class CollectionFlowTests(unittest.TestCase):
    """Verifica persistência parcial e limite de falhas da coleta."""

    @patch("flows.clima.salvar_coleta")
    @patch("flows.clima.salvar_coleta_sqlite")
    @patch("flows.clima.capturar_municipio.submit")
    @patch("flows.clima.unique_municipalities")
    @patch("flows.clima.load_policies", return_value=[{"apolice": "A"}] * 5)
    def test_exactly_twenty_percent_failures_still_completes(
        self,
        _load_policies: Mock,
        unique: Mock,
        submit: Mock,
        save_sqlite: Mock,
        save: Mock,
    ) -> None:
        """Permite concluir quando exatamente 20% das consultas falham.

        Args:
            _load_policies: Mock da leitura da carteira, injetado pelo patch.
            unique: Mock da deduplicação de municípios.
            submit: Mock que fornece os futures das tasks submetidas.
            save_sqlite: Mock da persistência SQLite.
            save: Mock da persistência da coleta.
        """
        municipalities = [municipality(f"City {index}") for index in range(5)]
        unique.return_value = municipalities
        futures = [Mock() for _ in municipalities]
        for index, future in enumerate(futures):
            if index == 0:
                future.result.side_effect = RuntimeError("timeout")
            else:
                future.result.return_value = successful_result(
                    municipalities[index]["municipio"]
                )
        submit.side_effect = futures

        result = coletar_dados_climaticos("2026-12-13")

        self.assertEqual(result["failed_count"], 1)
        self.assertEqual(result["total_municipalities"], 5)
        self.assertEqual(len(result["municipalities"]), 4)
        save.assert_called_once()
        save_sqlite.assert_called_once()

    @patch("flows.clima.salvar_coleta")
    @patch("flows.clima.salvar_coleta_sqlite")
    @patch("flows.clima.capturar_municipio.submit")
    @patch("flows.clima.unique_municipalities")
    @patch("flows.clima.load_policies", return_value=[{"apolice": "A"}] * 5)
    def test_more_than_twenty_percent_persists_partial_result_then_fails(
        self,
        _load_policies: Mock,
        unique: Mock,
        submit: Mock,
        save_sqlite: Mock,
        save: Mock,
    ) -> None:
        """Persiste resultados parciais e falha acima do limite de 20%.

        Args:
            _load_policies: Mock da leitura da carteira, injetado pelo patch.
            unique: Mock da deduplicação de municípios.
            submit: Mock que fornece os futures das tasks submetidas.
            save_sqlite: Mock da persistência SQLite.
            save: Mock da persistência da coleta.
        """
        municipalities = [municipality(f"City {index}") for index in range(5)]
        unique.return_value = municipalities
        futures = [Mock() for _ in municipalities]
        for index, future in enumerate(futures):
            if index < 2:
                future.result.side_effect = RuntimeError("timeout")
            else:
                future.result.return_value = successful_result(
                    municipalities[index]["municipio"]
                )
        submit.side_effect = futures

        with self.assertRaisesRegex(RuntimeError, "mais de 20%"):
            coletar_dados_climaticos("2026-12-13")

        save.assert_called_once()
        save_sqlite.assert_called_once()
        persisted = save.call_args.args[0]
        self.assertEqual(persisted["failed_count"], 2)
        self.assertEqual(len(persisted["municipalities"]), 3)


if __name__ == "__main__":
    unittest.main()
