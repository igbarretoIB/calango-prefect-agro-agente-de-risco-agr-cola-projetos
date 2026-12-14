"""Testes de segurança para erros do provedor OpenWeatherMap."""

import unittest
from unittest.mock import Mock, patch

from flows.clima import _fetch_openweather_temperature


class OpenWeatherSecurityTests(unittest.TestCase):
    """Garante que erros do provedor não revelem dados da credencial."""

    @patch("flows.clima.requests.get")
    def test_http_error_does_not_expose_key_or_request_url(self, get: Mock) -> None:
        """Oculta chave e URL ao converter erro HTTP em RuntimeError.

        Args:
            get: Mock injetado pelo decorador para a requisição ao provedor.
        """
        response = Mock(status_code=401)
        get.return_value = response
        secret = "sample-secret-never-log"

        with self.assertRaises(RuntimeError) as context:
            _fetch_openweather_temperature(-19.9, -43.9, secret)

        self.assertNotIn(secret, str(context.exception))
        self.assertNotIn("api.openweathermap.org", str(context.exception))
        self.assertIn("HTTP 401", str(context.exception))


if __name__ == "__main__":
    unittest.main()
