"""Flows independentes de coleta meteorológica e análise de apólices."""

from datetime import date, datetime
from math import isfinite
import os
from pathlib import Path
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import requests
from prefect import flow, task
from prefect.blocks.system import Secret
from prefect.logging import get_run_logger

from flows.logic import (
    decide_policies,
    failure_rate_exceeded,
    load_policies_database as load_policies,
    temperature_is_suspicious,
    unique_municipalities,
)
from flows.storage import load_latest_snapshot, save_snapshot
from src.persistencia import salvar_coleta_sqlite, salvar_decisoes_sqlite

TIME_ZONE = "America/Sao_Paulo"
SECRET_BLOCK_NAME = "openweathermap-api-key"


def _reference_date(value: str | None) -> str:
    """Normaliza uma data ou timestamp para o calendário de São Paulo.

    Args:
        value: Data ISO, timestamp ISO 8601 ou ``None`` para a data atual.

    Returns:
        Data no formato ``AAAA-MM-DD`` em ``America/Sao_Paulo``.

    Raises:
        ValueError: Se o valor não for uma data nem um timestamp ISO válido.
    """
    if value is None:
        return datetime.now(ZoneInfo(TIME_ZONE)).date().isoformat()
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as exc:
        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(
                "A referência deve ser AAAA-MM-DD ou um timestamp ISO 8601."
            ) from exc
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=ZoneInfo(TIME_ZONE))
        return timestamp.astimezone(ZoneInfo(TIME_ZONE)).date().isoformat()


def _finite_temperature(value: object, source: str) -> float:
    """Valida uma temperatura numérica finita recebida de uma fonte.

    Args:
        value: Valor de temperatura retornado pela fonte.
        source: Nome da fonte usado na mensagem de erro.

    Returns:
        Temperatura convertida para ``float``.

    Raises:
        ValueError: Se o valor não for numérico finito.
    """
    if not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{source} retornou uma temperatura inválida.")
    return float(value)


def _fetch_openweather_temperature(
    latitude: float,
    longitude: float,
    api_key: str,
) -> float:
    """Consulta e valida a temperatura atual no OpenWeatherMap.

    Args:
        latitude: Latitude do município.
        longitude: Longitude do município.
        api_key: Credencial obtida do Secret Block Prefect.

    Returns:
        Temperatura atual em graus Celsius.

    Raises:
        RuntimeError: Se houver falha de conexão, status HTTP não exitoso ou
            resposta inválida. A credencial não é incluída na mensagem.
    """
    try:
        response = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={
                "lat": latitude,
                "lon": longitude,
                "appid": api_key,
                "units": "metric",
            },
            timeout=(5, 20),
        )
    except requests.RequestException:
        raise RuntimeError("OpenWeatherMap indisponível por erro de conexão.") from None
    if response.status_code != 200:
        raise RuntimeError(
            f"OpenWeatherMap respondeu HTTP {response.status_code}; "
            "verifique a disponibilidade da API key no Secret Block."
        )
    try:
        payload = response.json()
        return _finite_temperature(payload["main"]["temp"], "OpenWeatherMap")
    except (KeyError, TypeError, ValueError):
        raise RuntimeError("OpenWeatherMap retornou dados inválidos.") from None


@task(retries=2, retry_delay_seconds=15, log_prints=True)
def capturar_municipio(
    municipality: dict[str, Any],
    reference_date: str,
) -> dict[str, Any]:
    """Consulta as duas fontes uma vez para um município.

    Args:
        municipality: Nome e coordenadas do município.
        reference_date: Data de referência no formato ``AAAA-MM-DD``.

    Returns:
        Dados de chuva, temperaturas, divergência e indicador de suspeita.

    Raises:
        RuntimeError: Se uma das fontes falhar ou retornar dados inválidos.
    """
    logger = get_run_logger()
    name = municipality["municipio"]
    meteo_api = os.environ.get("OPENMETEO_API_URL", "http://openmeteo-api:8000").rstrip(
        "/"
    )
    try:
        meteo_response = requests.get(
            f"{meteo_api}/v1/weather",
            params={
                "latitude": municipality["latitude"],
                "longitude": municipality["longitude"],
                "reference_date": reference_date,
            },
            timeout=(5, 30),
        )
        meteo_response.raise_for_status()
        meteo = meteo_response.json()
    except requests.RequestException:
        raise RuntimeError("API Open-Meteo indisponível para este município.") from None
    except ValueError:
        raise RuntimeError("API Open-Meteo retornou JSON inválido.") from None

    api_key = Secret.load(SECRET_BLOCK_NAME).get()
    temperature_openweather: float | None = None
    suspicious = False
    difference: float | None = None
    temperature_meteo = _finite_temperature(
        meteo.get("temperature_current_c"), "Open-Meteo"
    )
    if api_key:
        try:
            temperature_openweather = _fetch_openweather_temperature(
                municipality["latitude"],
                municipality["longitude"],
                api_key,
            )
            difference = round(
                abs(temperature_meteo - temperature_openweather),
                2,
            )
            suspicious = temperature_is_suspicious(
                temperature_meteo,
                temperature_openweather,
            )
        except RuntimeError as exc:
            suspicious = True
            logger.warning(
                "%s: comparação OpenWeatherMap indisponível: %s",
                name,
                exc,
            )
    else:
        suspicious = True
        logger.warning(
            "%s: Secret Block OpenWeatherMap vazio; usando apenas Open-Meteo.",
            name,
        )
    result = {
        "municipio": name,
        "temperature_openmeteo_c": temperature_meteo,
        "temperature_observed_date": datetime.now(ZoneInfo(TIME_ZONE))
        .date()
        .isoformat(),
        "temperature_openweathermap_c": temperature_openweather,
        "temperature_difference_c": difference,
        "suspeito": suspicious,
        "rainfall_last_30d_mm": meteo["rainfall_last_30d_mm"],
        "rainfall_next_7d_mm": meteo["rainfall_next_7d_mm"],
        "daily_history": meteo["daily_history"],
        "daily_forecast": meteo["daily_forecast"],
    }
    logger.info(
        "%s: chuva 30d=%.2f mm, previsão 7d=%.2f mm, diferença=%.2f °C%s",
        name,
        result["rainfall_last_30d_mm"],
        result["rainfall_next_7d_mm"],
        result["temperature_difference_c"],
        " — SUSPEITO" if suspicious else "",
    )
    return result


@task(log_prints=True)
def salvar_coleta(collection: dict[str, Any]) -> str:
    """Salva o resultado da coleta antes da validação do limite de falhas.

    Args:
        collection: Resultado parcial ou completo da coleta.

    Returns:
        Caminho do snapshot salvo.
    """
    path = save_snapshot("coletas", collection["reference_date"], collection)
    get_run_logger().info("Snapshot de coleta salvo em %s", path)
    return str(path)


@flow(name="coletar-dados-climaticos", log_prints=True)
def coletar_dados_climaticos(referencia: str | None = None) -> dict[str, Any]:
    """Coleta municípios em paralelo e preserva falhas isoladas.

    Args:
        referencia: Data ou timestamp ISO opcional para a coleta.

    Returns:
        Resultados, falhas e metadados da coleta persistida.

    Raises:
        ValueError: Se a referência ou carteira forem inválidas.
        RuntimeError: Se mais de 20% dos municípios falharem.
    """
    logger = get_run_logger()
    reference = _reference_date(referencia)
    project_root = Path(__file__).resolve().parents[3]
    policies = load_policies(
        Path(
            os.environ.get(
                "CARTEIRA_DB", str(project_root / "data" / "calango.sqlite3")
            )
        )
    )
    municipalities = unique_municipalities(policies)

    futures = [
        capturar_municipio.submit(municipality, reference)
        for municipality in municipalities
    ]
    results: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for municipality, future in zip(municipalities, futures):
        try:
            results.append(future.result())
        except Exception as exc:
            message = str(exc) or "Falha sem detalhes."
            failures.append({"municipio": municipality["municipio"], "erro": message})
            logger.error(
                "Falha na coleta de %s: %s", municipality["municipio"], message
            )

    collection = {
        "reference_date": reference,
        "created_at": datetime.now(ZoneInfo(TIME_ZONE)).isoformat(),
        "run_id": str(uuid4()),
        "total_municipalities": len(municipalities),
        "failed_count": len(failures),
        "municipalities": results,
        "failed_municipalities": failures,
        "policies": policies,
    }
    salvar_coleta(collection)
    salvar_coleta_sqlite(collection)
    failure_ratio = len(failures) / len(municipalities)
    logger.info(
        "Coleta finalizada: %d/%d municípios falharam (%.1f%%).",
        len(failures),
        len(municipalities),
        failure_ratio * 100,
    )
    if failures:
        logger.warning(
            "Municípios para conferência manual: %s",
            ", ".join(item["municipio"] for item in failures),
        )
    if failure_rate_exceeded(len(failures), len(municipalities)):
        raise RuntimeError(
            f"Coleta interrompida: {len(failures)} de {len(municipalities)} "
            "municípios falharam (mais de 20%)."
        )
    return collection


@task(log_prints=True)
def calcular_decisoes(collection: dict[str, Any]) -> dict[str, Any]:
    """Calcula indenizações, alertas e casos de revisão manual.

    Args:
        collection: Coleta validada ou parcialmente concluída.

    Returns:
        Decisões e metadados da execução, também persistidos em snapshot.
    """
    decisions = decide_policies(collection["policies"], collection)
    result = {
        "reference_date": collection["reference_date"],
        "created_at": datetime.now(ZoneInfo(TIME_ZONE)).isoformat(),
        "run_id": str(uuid4()),
        "collection_run_id": collection.get("run_id"),
        "decisions": decisions,
    }
    path = save_snapshot("indenizacoes", collection["reference_date"], result)
    salvar_decisoes_sqlite(result)
    logger = get_run_logger()
    logger.info("Snapshot de decisões salvo em %s", path)
    logger.info(
        "Resultado: %d indenizações, %d alertas e %d conferências manuais.",
        len(decisions["indemnities"]),
        len(decisions["alerts"]),
        len(decisions["manual_checks"]),
    )
    for item in decisions["indemnities"]:
        logger.info(
            "INDENIZAÇÃO SIMULADA %s | %s | R$ %.2f | chuva prevista %.2f mm",
            item["apolice"],
            item["municipio"],
            item["valor_indenizacao"],
            item["chuva_prevista_7d_mm"],
        )
    for item in decisions["alerts"]:
        logger.warning(
            "ALERTA SIMULADO %s | %s | chuva prevista %.2f mm",
            item["apolice"],
            item["municipio"],
            item["chuva_prevista_7d_mm"],
        )
    for item in decisions["manual_checks"]:
        logger.warning(
            "CONFERÊNCIA MANUAL %s | %s | %s",
            item["apolice"],
            item["municipio"],
            item["motivo"],
        )
    return result


@flow(name="processar-indenizacoes", log_prints=True)
def processar_indenizacoes(referencia: str | None = None) -> dict[str, Any]:
    """Processa a coleta persistida sem transportar dados pela Automation.

    Args:
        referencia: Data ou timestamp ISO da coleta a processar.

    Returns:
        Decisões de indenização, alertas e revisão manual.

    Raises:
        FileNotFoundError: Se não houver snapshot de coleta para a referência.
        RuntimeError: Se mais de 20% dos municípios da coleta tiverem falhado.
    """
    reference = _reference_date(referencia)
    collection = load_latest_snapshot("coletas", reference)
    if failure_rate_exceeded(
        collection["failed_count"], collection["total_municipalities"]
    ):
        raise RuntimeError(
            f"Não é possível processar {reference}: a coleta teve mais de 20% "
            "de municípios com falha."
        )
    return calcular_decisoes(collection)
