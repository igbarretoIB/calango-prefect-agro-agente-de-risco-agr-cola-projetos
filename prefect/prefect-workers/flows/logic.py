"""Validação da carteira e regras de decisão do seguro paramétrico."""

import csv
import sqlite3
from contextlib import closing
from math import isfinite
from pathlib import Path
from typing import Any

from src.risco import classificar_precipitacao, classificar_temperatura, combinar_riscos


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
        "precipitacao_minima_mm",
        "temperatura_maxima_c",
        "valor_segurado",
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
                    "precipitacao_minima_mm": float(row["precipitacao_minima_mm"]),
                    "temperatura_maxima_c": float(row["temperatura_maxima_c"]),
                    "valor_segurado": float(row["valor_segurado"]),
                }
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"Dados inválidos em carteira.csv, linha {line_number}."
                ) from exc
            if not policy["apolice"] or not policy["municipio"]:
                raise ValueError(
                    f"Apólice ou município ausente em carteira.csv, linha {line_number}."
                )
            if (
                not (0 < policy["precipitacao_minima_mm"] < 15)
                or not (27 < policy["temperatura_maxima_c"] <= 45)
                or not (0 <= policy["valor_segurado"] < float("inf"))
            ):
                raise ValueError(
                    f"Limite ou valor segurado inválido na linha {line_number}."
                )
            policies.append(policy)
    if not policies:
        raise ValueError("carteira.csv não contém apólices.")
    return policies


def load_policies_database(database: Path) -> list[dict[str, Any]]:
    """Le apolices simuladas confirmadas no SQLite compartilhado.

    Args:
        database: Base de cadastro e seguros.

    Returns:
        Apolices confirmadas para a coleta climatica.

    Raises:
        FileNotFoundError: Se a base nao estiver disponivel.
        ValueError: Se a carteira estiver vazia ou contiver limites invalidos.
    """
    if not database.is_file():
        raise FileNotFoundError("Base de seguros nao encontrada.")
    with closing(
        sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)
    ) as connection:
        connection.row_factory = sqlite3.Row
        policies = [
            dict(row)
            for row in connection.execute(
                """SELECT apolice, municipio, uf, latitude, longitude, cultura,
                          precipitacao_minima_mm, temperatura_maxima_c, valor_segurado
                   FROM seguros_simulados ORDER BY apolice"""
            )
        ]
    if not policies:
        raise ValueError("A carteira nao contem apolices.")
    for policy in policies:
        if not (
            policy["apolice"]
            and policy["municipio"]
            and policy["cultura"]
            and 5 <= policy["precipitacao_minima_mm"] <= 10
            and 30 <= policy["temperatura_maxima_c"] <= 45
            and 0 <= policy["valor_segurado"] < float("inf")
            and isfinite(policy["latitude"])
            and -90 <= policy["latitude"] <= 90
            and isfinite(policy["longitude"])
            and -180 <= policy["longitude"] <= 180
        ):
            raise ValueError("A carteira contem uma apolice invalida.")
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
                    "chuva_prevista_7d_mm": None,
                }
            )
            continue
        if weather is None:
            manual_checks.append(
                {
                    **policy,
                    "motivo": "Município ausente no resultado da coleta.",
                    "chuva_prevista_7d_mm": None,
                }
            )
            continue
        if weather["suspeito"]:
            manual_checks.append(
                {
                    **policy,
                    "motivo": "Diferença de temperatura superior a 3 °C entre fontes.",
                    "chuva_prevista_7d_mm": weather["rainfall_next_7d_mm"],
                }
            )
            continue

        if collection.get("reference_date") and (
            weather.get("temperature_observed_date") != collection["reference_date"]
        ):
            manual_checks.append(
                {
                    **policy,
                    "motivo": "Temperatura atual não corresponde à data de referência.",
                }
            )
            continue

        try:
            temperatura = classificar_temperatura(
                weather["temperature_openmeteo_c"], policy["temperatura_maxima_c"]
            )
            precipitacao = classificar_precipitacao(
                weather["rainfall_next_7d_mm"], policy["precipitacao_minima_mm"]
            )
            nivel, fator = combinar_riscos(temperatura, precipitacao)
        except (KeyError, TypeError, ValueError):
            manual_checks.append({**policy, "motivo": "Dados climáticos inválidos."})
            continue
        registro = {
            **policy,
            "nivel": nivel,
            "fator": fator,
            "chuva_prevista_7d_mm": weather["rainfall_next_7d_mm"],
            "valor_indenizacao": round(policy["valor_segurado"] * fator, 2),
            "motivo": "Simulação baseada na temperatura atual e na chuva prevista.",
        }
        if nivel == "Crítico":
            indemnities.append(registro)
        elif nivel == "Alerta":
            alerts.append(registro)

    return {
        "indemnities": indemnities,
        "alerts": alerts,
        "manual_checks": manual_checks,
    }
