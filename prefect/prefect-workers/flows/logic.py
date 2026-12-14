"""Validação da carteira e regras de decisão do seguro paramétrico."""

import csv
from pathlib import Path
from typing import Any


def municipality_key(name: str) -> str:
    """Gera uma chave normalizada para agrupar municípios.

    Args:
        name: Nome original do município.

    Returns:
        Nome em minúsculas, com espaços consecutivos reduzidos a um.
    """
    return " ".join(name.casefold().split())


def load_policies(csv_path: Path) -> list[dict[str, Any]]:
    """Lê e valida as apólices da carteira CSV.

    Args:
        csv_path: Caminho do arquivo CSV da carteira.

    Returns:
        Apólices convertidas para registros com campos numéricos validados.

    Raises:
        ValueError: Se faltarem colunas, houver dados inválidos ou a carteira
            estiver vazia.
        OSError: Se o arquivo não puder ser aberto.
    """
    policies: list[dict[str, Any]] = []
    required = {
        "apolice",
        "municipio",
        "latitude",
        "longitude",
        "cultura",
        "limite_chuva_mm",
        "valor_segurado",
        "fator",
    }
    with csv_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("carteira.csv não contém todas as colunas obrigatórias.")
        for line_number, row in enumerate(reader, start=2):
            try:
                policy = {
                    "apolice": row["apolice"].strip(),
                    "municipio": row["municipio"].strip(),
                    "latitude": float(row["latitude"]),
                    "longitude": float(row["longitude"]),
                    "cultura": row["cultura"].strip(),
                    "limite_chuva_mm": float(row["limite_chuva_mm"]),
                    "valor_segurado": float(row["valor_segurado"]),
                    "fator": float(row["fator"]),
                }
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"Dados inválidos em carteira.csv, linha {line_number}."
                ) from exc
            if not policy["apolice"] or not policy["municipio"]:
                raise ValueError(
                    f"Apólice ou município ausente em carteira.csv, linha {line_number}."
                )
            if policy["limite_chuva_mm"] <= 0 or policy["valor_segurado"] < 0:
                raise ValueError(
                    f"Limite ou valor segurado inválido na linha {line_number}."
                )
            policies.append(policy)
    if not policies:
        raise ValueError("carteira.csv não contém apólices.")
    return policies


def unique_municipalities(
    policies: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Retorna uma coordenada por município e rejeita conflitos.

    Args:
        policies: Apólices validadas que contêm nome e coordenadas.

    Returns:
        Lista deduplicada de municípios com uma coordenada cada.

    Raises:
        ValueError: Se um município aparecer com coordenadas divergentes.
    """
    municipalities: dict[str, dict[str, Any]] = {}
    for policy in policies:
        key = municipality_key(policy["municipio"])
        municipality = municipalities.get(key)
        if municipality is None:
            municipalities[key] = {
                "municipio": policy["municipio"],
                "latitude": policy["latitude"],
                "longitude": policy["longitude"],
            }
        elif (
            municipality["latitude"] != policy["latitude"]
            or municipality["longitude"] != policy["longitude"]
        ):
            raise ValueError(
                f"Coordenadas divergentes para {policy['municipio']} em carteira.csv."
            )
    return list(municipalities.values())


def failure_rate_exceeded(failed: int, total: int, threshold: float = 0.20) -> bool:
    """Verifica se a proporção de falhas excede o limite configurado.

    Args:
        failed: Quantidade de municípios que falharam.
        total: Quantidade total de municípios consultados.
        threshold: Proporção máxima permitida, inclusiva.

    Returns:
        ``True`` somente quando a taxa é estritamente maior que o limite.

    Raises:
        ValueError: Se ``total`` não for positivo.
    """
    if total <= 0:
        raise ValueError("A coleta precisa conter ao menos um município.")
    return failed / total > threshold


def temperature_is_suspicious(openmeteo_c: float, openweathermap_c: float) -> bool:
    """Marca divergência entre fontes somente acima de 3 °C.

    Args:
        openmeteo_c: Temperatura reportada pelo Open-Meteo.
        openweathermap_c: Temperatura reportada pelo OpenWeatherMap.

    Returns:
        ``True`` se a diferença absoluta for estritamente maior que 3 °C.
    """
    return abs(openmeteo_c - openweathermap_c) > 3


def decide_policies(
    policies: list[dict[str, Any]],
    collection: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Classifica apólices em indenização, alerta ou revisão manual.

    Args:
        policies: Apólices validadas da carteira.
        collection: Dados meteorológicos e falhas por município.

    Returns:
        Dicionário com as listas ``indemnities``, ``alerts`` e
        ``manual_checks``.
    """
    weather_by_municipality = {
        municipality_key(item["municipio"]): item
        for item in collection["municipalities"]
    }
    failures_by_municipality = {
        municipality_key(item["municipio"]): item["erro"]
        for item in collection["failed_municipalities"]
    }

    indemnities: list[dict[str, Any]] = []
    alerts: list[dict[str, Any]] = []
    manual_checks: list[dict[str, Any]] = []

    for policy in policies:
        municipality = policy["municipio"]
        key = municipality_key(municipality)
        weather = weather_by_municipality.get(key)
        failure = failures_by_municipality.get(key)

        if failure is not None:
            manual_checks.append(
                {
                    **policy,
                    "motivo": f"Falha na coleta: {failure}",
                    "chuva_30d_mm": None,
                }
            )
            continue
        if weather is None:
            manual_checks.append(
                {
                    **policy,
                    "motivo": "Município ausente no resultado da coleta.",
                    "chuva_30d_mm": None,
                }
            )
            continue
        if weather["suspeito"]:
            manual_checks.append(
                {
                    **policy,
                    "motivo": "Diferença de temperatura superior a 3 °C entre fontes.",
                    "chuva_30d_mm": weather["rainfall_last_30d_mm"],
                }
            )
            continue

        rainfall = weather["rainfall_last_30d_mm"]
        threshold = policy["limite_chuva_mm"]
        if rainfall < threshold:
            indemnities.append(
                {
                    **policy,
                    "chuva_30d_mm": rainfall,
                    "valor_indenizacao": round(
                        policy["valor_segurado"] * policy["fator"], 2
                    ),
                    "motivo": "Acumulado de chuva abaixo do limite contratado.",
                }
            )
        elif (
            threshold <= rainfall <= 1.2 * threshold
            and weather["rainfall_next_7d_mm"] < 5
        ):
            alerts.append(
                {
                    **policy,
                    "chuva_30d_mm": rainfall,
                    "chuva_prevista_7d_mm": weather["rainfall_next_7d_mm"],
                    "motivo": "Próximo do gatilho e com previsão inferior a 5 mm.",
                }
            )

    return {
        "indemnities": indemnities,
        "alerts": alerts,
        "manual_checks": manual_checks,
    }
