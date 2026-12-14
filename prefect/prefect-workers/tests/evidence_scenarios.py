"""Runs isolated Prefect flows with deterministic provider responses for evidence."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import requests

from flows.clima import coletar_dados_climaticos, processar_indenizacoes
from flows.logic import load_policies, unique_municipalities
from flows.storage import load_latest_snapshot

REFERENCE_DATE = "2026-12-13"
SUSPECT_MUNICIPALITY = "Unaí"
FAILED_MUNICIPALITY = "Janaúba"
ALERT_MUNICIPALITY = "Uberaba"


class _ControlledResponse:
    """Resposta HTTP falsa para cenários determinísticos de evidência."""

    def __init__(self, status_code: int, payload: dict) -> None:
        """Inicializa uma resposta simulada.

        Args:
            status_code: Código HTTP que será apresentado ao flow.
            payload: Objeto retornado pela chamada a ``json``.
        """
        self.status_code = status_code
        self._payload = payload

    def raise_for_status(self) -> None:
        """Reproduz a exceção HTTP para respostas de erro."""
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"Controlled provider response: HTTP {self.status_code}"
            )

    def json(self) -> dict:
        """Retorna o payload controlado do cenário.

        Returns:
            Objeto JSON simulado para a resposta HTTP.
        """
        return self._payload


class _ControlledSecret:
    """Secret em memória que não acessa a credencial de produção."""

    def get(self) -> str:
        """Retorna um marcador de teste, nunca uma chave real.

        Returns:
            String sentinela sem validade como credencial real.
        """
        return "TEST-ONLY-NOT-A-REAL-KEY"


def _run_scenarios() -> None:
    """Executa os cenários simulados de suspeita, falha e decisão.

    Raises:
        RuntimeError: Se algum flow ou resultado observado divergir do
            comportamento esperado para os cenários.
    """
    policies = load_policies(Path("carteira.csv"))
    municipalities = unique_municipalities(policies)
    municipality_by_coordinates = {
        (float(item["latitude"]), float(item["longitude"])): item["municipio"]
        for item in municipalities
    }
    original_get = requests.get
    failed_municipalities: set[str] = set()

    def controlled_get(
        url: str,
        params: dict | None = None,
        timeout: object = None,
        **kwargs: object,
    ) -> _ControlledResponse:
        """Fornece respostas determinísticas para os dois provedores.

        Args:
            url: URL do provedor chamada pelo flow.
            params: Parâmetros da consulta que identificam o município.
            timeout: Timeout original da chamada, preservado na assinatura.
            **kwargs: Argumentos adicionais da chamada HTTP.

        Returns:
            Resposta simulada para Open-Meteo ou OpenWeatherMap.
        """
        if url.rstrip("/").endswith("/v1/weather"):
            name = municipality_by_coordinates[
                (float(params["latitude"]), float(params["longitude"]))
            ]
            if name in failed_municipalities:
                return _ControlledResponse(503, {})
            rainfall = 190.0 if name == ALERT_MUNICIPALITY else 0.0
            return _ControlledResponse(
                200,
                {
                    "temperature_current_c": 20.0,
                    "rainfall_last_30d_mm": rainfall,
                    "rainfall_next_7d_mm": 2.0,
                    "daily_history": [],
                    "daily_forecast": [],
                },
            )
        if "api.openweathermap.org" in url:
            name = municipality_by_coordinates[
                (float(params["lat"]), float(params["lon"]))
            ]
            temperature = 24.0 if name == SUSPECT_MUNICIPALITY else 21.0
            return _ControlledResponse(200, {"main": {"temp": temperature}})
        return original_get(url, params=params, timeout=timeout, **kwargs)

    with TemporaryDirectory(prefix="prefect-controlled-evidence-") as data_dir:
        with patch.dict(os.environ, {"CLIMATE_DATA_DIR": data_dir}):
            with patch("flows.clima.requests.get", side_effect=controlled_get):
                with patch(
                    "flows.clima.Secret.load",
                    return_value=_ControlledSecret(),
                ):
                    failed_municipalities = {FAILED_MUNICIPALITY}
                    collection_state = coletar_dados_climaticos.with_options(
                        name="evidencia-coleta-controlada-final"
                    )(REFERENCE_DATE, return_state=True)
                    print(f"SCENARIO=coleta-controlada STATUS={collection_state.name}")
                    print(
                        "FLOW_RUN_ID="
                        f"{collection_state.state_details.flow_run_id}"
                    )
                    if collection_state.name != "Completed":
                        raise RuntimeError(
                            "The controlled below-threshold scenario did not complete."
                        )

                    collection = collection_state.result()
                    suspects = [
                        item["municipio"]
                        for item in collection["municipalities"]
                        if item["suspeito"]
                    ]
                    failures = [
                        item["municipio"]
                        for item in collection["failed_municipalities"]
                    ]
                    print(
                        "MUNICIPIOS_SUSPEITOS="
                        f"{json.dumps(suspects, ensure_ascii=True)}"
                    )
                    print(
                        "MUNICIPIOS_FALHOS="
                        f"{json.dumps(failures, ensure_ascii=True)}"
                    )
                    print(
                        f"FALHAS={collection['failed_count']}/"
                        f"{collection['total_municipalities']}"
                    )
                    if suspects != [SUSPECT_MUNICIPALITY]:
                        raise RuntimeError("The controlled suspect was not detected.")
                    if failures != [FAILED_MUNICIPALITY]:
                        raise RuntimeError("The controlled provider failure was not recorded.")

                    decisions_state = processar_indenizacoes.with_options(
                        name="evidencia-decisoes-controladas-final"
                    )(REFERENCE_DATE, return_state=True)
                    print(f"SCENARIO=decisoes-controladas STATUS={decisions_state.name}")
                    print(
                        "FLOW_RUN_ID="
                        f"{decisions_state.state_details.flow_run_id}"
                    )
                    if decisions_state.name != "Completed":
                        raise RuntimeError(
                            "The controlled decisions scenario did not complete."
                        )

                    decisions = decisions_state.result()["decisions"]
                    print(
                        "DECISOES: "
                        f"indenizacoes={len(decisions['indemnities'])}, "
                        f"alertas={len(decisions['alerts'])}, "
                        f"conferencia_manual={len(decisions['manual_checks'])}"
                    )
                    print(
                        f"ALERTA_DEMONSTRACAO={ALERT_MUNICIPALITY}; "
                        "chuva_30d=190.0mm; previsao_7d=2.0mm"
                    )
                    print(
                        f"REVISAO_DEMONSTRACAO={SUSPECT_MUNICIPALITY} (suspeito), "
                        f"{FAILED_MUNICIPALITY} (falha na coleta)"
                    )
                    if (
                        len(decisions["alerts"]) != 2
                        or len(decisions["manual_checks"]) != 4
                    ):
                        raise RuntimeError(
                            "The controlled alert/manual-review decisions differ."
                        )

                    failed_municipalities = {
                        "Janaúba",
                        "Januária",
                        "Teófilo Otoni",
                        "Governador Valadares",
                        "Varginha",
                    }
                    failed_state = coletar_dados_climaticos.with_options(
                        name="evidencia-coleta-acima-limite-final"
                    )(REFERENCE_DATE, return_state=True)
                    print(
                        "SCENARIO=coleta-acima-limite "
                        f"STATUS={failed_state.name}"
                    )
                    print(
                        "FLOW_RUN_ID="
                        f"{failed_state.state_details.flow_run_id}"
                    )
                    partial = load_latest_snapshot("coletas", REFERENCE_DATE)
                    failures = [
                        item["municipio"]
                        for item in partial["failed_municipalities"]
                    ]
                    print(
                        "MUNICIPIOS_FALHOS="
                        f"{json.dumps(failures, ensure_ascii=True)}"
                    )
                    print(
                        f"FALHAS={partial['failed_count']}/"
                        f"{partial['total_municipalities']}"
                    )
                    print(f"DETALHES={failed_state.message or ''}")
                    print(
                        "INDENIZACAO_AUTOMATICA=nao iniciada para a run "
                        "Failed de teste"
                    )
                    if failed_state.name != "Failed" or len(failures) != 5:
                        raise RuntimeError(
                            "The controlled above-threshold scenario did not fail."
                        )


if __name__ == "__main__":
    _run_scenarios()
