"""Testes unitários das regras de decisão e normalização."""

import unittest

from flows.logic import (
    decide_policies,
    failure_rate_exceeded,
    temperature_is_suspicious,
    unique_municipalities,
)
from flows.clima import _reference_date


def policy(number: str, municipality: str, limit: float = 100) -> dict:
    """Monta uma apólice de teste com valores padrão válidos.

    Args:
        number: Identificador da apólice de teste.
        municipality: Município associado à apólice.
        limit: Limite de chuva configurado na apólice.

    Returns:
        Registro de apólice com coordenadas e valores de teste.
    """
    return {
        "apolice": number,
        "municipio": municipality,
        "latitude": 0.0,
        "longitude": 0.0,
        "cultura": "soja",
        "limite_chuva_mm": limit,
        "valor_segurado": 1000.0,
        "fator": 0.4,
    }


class PipelineLogicTests(unittest.TestCase):
    """Testa regras de agrupamento, validação e decisão do pipeline."""

    def test_deduplicates_municipalities_and_rejects_coordinate_conflicts(self) -> None:
        """Deduplica nomes normalizados e rejeita coordenadas conflitantes."""
        policies = [policy("A", "Belo Horizonte"), policy("B", " belo horizonte ")]

        municipalities = unique_municipalities(policies)

        self.assertEqual(len(municipalities), 1)
        conflicting = [policies[0], {**policies[1], "latitude": 1.0}]
        with self.assertRaisesRegex(ValueError, "Coordenadas divergentes"):
            unique_municipalities(conflicting)

    def test_failure_threshold_is_strictly_greater_than_twenty_percent(self) -> None:
        """Aplica o limite de falhas como comparação estritamente maior."""
        self.assertFalse(failure_rate_exceeded(1, 5))
        self.assertTrue(failure_rate_exceeded(2, 5))

    def test_temperature_difference_must_be_strictly_above_three_degrees(self) -> None:
        """Marca suspeita somente quando a divergência supera 3 °C."""
        self.assertFalse(temperature_is_suspicious(20, 23))
        self.assertTrue(temperature_is_suspicious(20, 23.01))

    def test_reference_timestamp_uses_sao_paulo_calendar_date(self) -> None:
        """Normaliza timestamps considerando a data local de São Paulo."""
        self.assertEqual(
            _reference_date("2026-12-13T03:00:00+00:00"),
            "2026-12-13",
        )
        self.assertEqual(
            _reference_date("2026-12-13T01:00:00+00:00"),
            "2026-12-12",
        )

    def test_decisions_separate_payout_alert_and_manual_review(self) -> None:
        """Separa apólices em pagamento, alerta e revisão manual."""
        policies = [
            policy("PAYOUT", "Uberaba"),
            policy("ALERT", "Lavras"),
            policy("SUSPECT", "Unaí"),
            policy("FAILED", "Janaúba"),
            policy("NO-ALERT", "Araxá"),
        ]
        collection = {
            "municipalities": [
                {
                    "municipio": "Uberaba",
                    "suspeito": False,
                    "rainfall_last_30d_mm": 80,
                    "rainfall_next_7d_mm": 0,
                },
                {
                    "municipio": "Lavras",
                    "suspeito": False,
                    "rainfall_last_30d_mm": 100,
                    "rainfall_next_7d_mm": 4.9,
                },
                {
                    "municipio": "Unaí",
                    "suspeito": True,
                    "rainfall_last_30d_mm": 10,
                    "rainfall_next_7d_mm": 0,
                },
                {
                    "municipio": "Araxá",
                    "suspeito": False,
                    "rainfall_last_30d_mm": 110,
                    "rainfall_next_7d_mm": 5,
                },
            ],
            "failed_municipalities": [
                {"municipio": "Janaúba", "erro": "timeout"}
            ],
        }

        result = decide_policies(policies, collection)

        self.assertEqual(len(result["indemnities"]), 1)
        self.assertEqual(result["indemnities"][0]["valor_indenizacao"], 400)
        self.assertEqual(len(result["alerts"]), 1)
        self.assertEqual(result["alerts"][0]["apolice"], "ALERT")
        self.assertEqual(
            {item["apolice"] for item in result["manual_checks"]},
            {"SUSPECT", "FAILED"},
        )


if __name__ == "__main__":
    unittest.main()
