"""Testes de contrato e validação da API Open-Meteo."""

import unittest
from datetime import date, timedelta
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from api.app import app


class WeatherApiTests(unittest.TestCase):
    """Testa os contratos e as validações da API meteorológica."""

    def setUp(self) -> None:
        """Prepara cliente HTTP e resposta diária simulada do provedor."""
        self.client = TestClient(app)
        self.reference = date(2026, 12, 13)
        days = [self.reference - timedelta(days=offset) for offset in range(30, 0, -1)]
        days.extend(
            self.reference + timedelta(days=offset) for offset in range(7)
        )
        self.payload = {
            "current": {"temperature_2m": 22.5},
            "daily": {
                "time": [day.isoformat() for day in days],
                "precipitation_sum": [2.0] * 30 + [0.5] * 7,
            },
        }

    @patch("api.app.requests.get")
    def test_returns_exact_historical_and_forecast_windows(self, get: Mock) -> None:
        """Confirma os totais e limites exatos das janelas meteorológicas.

        Args:
            get: Mock injetado pelo decorador para a requisição ao provedor.
        """
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response

        result = self.client.get(
            "/v1/weather",
            params={
                "latitude": -19.92,
                "longitude": -43.94,
                "reference_date": self.reference.isoformat(),
            },
        )

        self.assertEqual(result.status_code, 200)
        body = result.json()
        self.assertEqual(body["temperature_current_c"], 22.5)
        self.assertEqual(body["rainfall_last_30d_mm"], 60.0)
        self.assertEqual(body["rainfall_next_7d_mm"], 3.5)
        self.assertEqual(len(body["daily_history"]), 30)
        self.assertEqual(len(body["daily_forecast"]), 7)
        self.assertEqual(body["daily_history"][-1]["date"], "2026-12-12")
        self.assertEqual(body["daily_forecast"][0]["date"], "2026-12-13")
        self.assertIsNone(body["weather_code_current"])
        self.assertIsNone(body["humidity_current_percent"])
        self.assertIsNone(body["daily_forecast"][0]["temperature_min_c"])
        self.assertIsNone(body["daily_forecast"][0]["weather_code"])
        self.assertEqual(get.call_args.kwargs["params"]["past_days"], 30)
        self.assertEqual(get.call_args.kwargs["params"]["forecast_days"], 7)

    @patch("api.app.requests.get")
    def test_rejects_incomplete_provider_series(self, get: Mock) -> None:
        """Confirma que uma série incompleta resulta em erro de gateway.

        Args:
            get: Mock injetado pelo decorador para a requisição ao provedor.
        """
        response = Mock()
        response.json.return_value = {
            "current": {"temperature_2m": 22.5},
            "daily": {"time": ["2026-12-13"], "precipitation_sum": [0]},
        }
        get.return_value = response

        result = self.client.get(
            "/v1/weather",
            params={
                "latitude": -19.92,
                "longitude": -43.94,
                "reference_date": self.reference.isoformat(),
            },
        )

        self.assertEqual(result.status_code, 502)
        self.assertIn("30 dias históricos", result.json()["detail"])

    def test_rejects_coordinates_outside_geographic_range(self) -> None:
        """Confirma que coordenadas fora dos limites são rejeitadas."""
        response = self.client.get(
            "/v1/weather",
            params={"latitude": 91, "longitude": 0},
        )

        self.assertEqual(response.status_code, 422)

    @patch("api.app.requests.get")
    def test_returns_daily_temperature_and_wind(self, get: Mock) -> None:
        """Retorna as novas variáveis sem alterar as janelas de chuva.

        Args:
            get: Mock da requisição meteorológica.
        """
        self.payload["current"]["wind_speed_10m"] = 12.0
        self.payload["daily"]["temperature_2m_mean"] = [23.0] * 37
        self.payload["daily"]["wind_speed_10m_max"] = [17.0] * 37
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response
        result = self.client.get(
            "/v1/weather",
            params={"latitude": -19.92, "longitude": -43.94,
                    "reference_date": self.reference.isoformat()},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["wind_speed_current_kmh"], 12.0)
        self.assertEqual(result.json()["daily_history"][0]["temperature_mean_c"], 23.0)
        self.assertEqual(result.json()["daily_forecast"][0]["wind_speed_max_kmh"], 17.0)

    @patch("api.app.requests.get")
    def test_returns_conditions_humidity_and_daily_extremes(self, get: Mock) -> None:
        """Fornece condicao atual, dia/noite e previsao para cada dia."""
        self.payload["current"].update(
            {"relative_humidity_2m": 75, "weather_code": 0, "is_day": 0}
        )
        self.payload["daily"].update(
            {
                "temperature_2m_min": [18.5] * 37,
                "temperature_2m_max": [27.5] * 37,
                "weather_code": [61] * 37,
            }
        )
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response
        result = self.client.get(
            "/v1/weather",
            params={"latitude": -19.92, "longitude": -43.94,
                    "reference_date": self.reference.isoformat()},
        )
        self.assertEqual(result.status_code, 200)
        body = result.json()
        self.assertEqual(body["humidity_current_percent"], 75)
        self.assertEqual(body["weather_code_current"], 0)
        self.assertIs(body["is_day"], False)
        self.assertEqual(body["daily_forecast"][0]["temperature_min_c"], 18.5)
        self.assertEqual(body["daily_forecast"][0]["temperature_max_c"], 27.5)
        self.assertEqual(body["daily_forecast"][0]["weather_code"], 61)
        self.assertIn("weather_code", get.call_args.kwargs["params"]["daily"])
        self.assertIn("relative_humidity_2m", get.call_args.kwargs["params"]["current"])

    @patch("api.app.requests.get")
    def test_rejects_invalid_weather_data(self, get: Mock) -> None:
        """Rejeita codigo, umidade e indicador de dia/noite invalidos."""
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response
        params = {"latitude": -19.92, "longitude": -43.94,
                  "reference_date": self.reference.isoformat()}
        for field, value in (
            ("weather_code", 1.5),
            ("relative_humidity_2m", 101),
            ("is_day", 2),
        ):
            with self.subTest(field=field):
                self.payload["current"][field] = value
                self.assertEqual(self.client.get("/v1/weather", params=params).status_code, 502)
                del self.payload["current"][field]
        self.payload["daily"]["weather_code"] = [61] * 36 + ["chuva"]
        self.assertEqual(self.client.get("/v1/weather", params=params).status_code, 502)

    @patch("api.app.requests.get")
    def test_rejects_misaligned_optional_series(self, get: Mock) -> None:
        """Rejeita uma série adicional que não corresponda às datas.

        Args:
            get: Mock da requisição meteorológica.
        """
        self.payload["daily"]["temperature_2m_mean"] = [23.0]
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response
        result = self.client.get(
            "/v1/weather",
            params={"latitude": -19.92, "longitude": -43.94,
                    "reference_date": self.reference.isoformat()},
        )
        self.assertEqual(result.status_code, 502)

    @patch("api.app.requests.get")
    def test_rejects_duplicate_days_despite_correct_series_length(self, get: Mock) -> None:
        """Impede comparar dias duplicados como se fossem series completas.

        Args:
            get: Mock da requisição meteorológica.
        """
        self.payload["daily"]["time"][0] = self.payload["daily"]["time"][1]
        response = Mock()
        response.json.return_value = self.payload
        get.return_value = response
        result = self.client.get(
            "/v1/weather",
            params={"latitude": -19.92, "longitude": -43.94,
                    "reference_date": self.reference.isoformat()},
        )
        self.assertEqual(result.status_code, 502)


if __name__ == "__main__":
    unittest.main()
