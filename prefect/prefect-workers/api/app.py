"""API HTTP interna para coleta de dados do Open-Meteo."""

from datetime import date, datetime, timedelta
from math import isfinite
from typing import Annotated
from zoneinfo import ZoneInfo

import requests
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

TIME_ZONE = "America/Sao_Paulo"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

app = FastAPI(
    title="Calango Agro - API meteorológica",
    description="Consulta chuva e temperatura atuais no Open-Meteo.",
    version="1.0.0",
)


class DailyRain(BaseModel):
    """Representa a precipitação observada ou prevista em um dia."""

    date: date
    precipitation_mm: float
    temperature_mean_c: float | None = None
    temperature_min_c: float | None = None
    temperature_max_c: float | None = None
    wind_speed_max_kmh: float | None = None
    weather_code: int | None = None


class WeatherSummary(BaseModel):
    """Agrupa a temperatura atual e as janelas de chuva da consulta."""

    reference_date: date
    temperature_current_c: float
    wind_speed_current_kmh: float | None = None
    humidity_current_percent: float | None = None
    weather_code_current: int | None = None
    is_day: bool | None = None
    rainfall_last_30d_mm: float
    rainfall_next_7d_mm: float
    daily_history: list[DailyRain]
    daily_forecast: list[DailyRain]


def _finite_number(value: object, field: str) -> float:
    """Valida e converte para float um valor numérico finito do provedor.

    Args:
        value: Valor recebido na resposta do Open-Meteo.
        field: Nome do campo usado para contextualizar a mensagem de erro.

    Returns:
        O valor convertido para ``float``.

    Raises:
        HTTPException: Se o valor não for numérico finito.
    """
    if not isinstance(value, (int, float)) or not isfinite(value):
        raise HTTPException(
            status_code=502,
            detail=f"Open-Meteo retornou um valor inválido para {field}.",
        )
    return float(value)


def _weather_code(value: object) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 99:
        raise HTTPException(status_code=502, detail="Código meteorológico inválido.")
    return value


@app.get("/health", tags=["Operação"])
def health() -> dict[str, str]:
    """Indica que a API está disponível.

    Returns:
        Um objeto JSON com o estado operacional da API.
    """
    return {"status": "ok"}


@app.get("/v1/weather", response_model=WeatherSummary, tags=["Clima"])
def get_weather(
    latitude: Annotated[float, Query(ge=-90, le=90)],
    longitude: Annotated[float, Query(ge=-180, le=180)],
    reference_date: date | None = None,
) -> WeatherSummary:
    """Retorna chuva histórica/prevista e temperatura atual de uma coordenada.

    Args:
        latitude: Latitude dentro do intervalo geográfico de -90 a 90.
        longitude: Longitude dentro do intervalo geográfico de -180 a 180.
        reference_date: Data opcional que ancora as janelas de 30 e 7 dias.

    Returns:
        Temperatura atual, acumulados e séries diárias de chuva.

    Raises:
        HTTPException: Se o provedor estiver indisponível ou retornar dados
            inválidos, incompletos ou incompatíveis com as janelas solicitadas.
    """
    reference = reference_date or datetime.now(ZoneInfo(TIME_ZONE)).date()
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": (
            "precipitation_sum,temperature_2m_mean,temperature_2m_min,"
            "temperature_2m_max,wind_speed_10m_max,weather_code"
        ),
        "current": (
            "temperature_2m,wind_speed_10m,relative_humidity_2m,weather_code,is_day"
        ),
        "past_days": 30,
        "forecast_days": 7,
        "timezone": TIME_ZONE,
    }

    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=(5, 20))
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Não foi possível consultar o Open-Meteo.",
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Open-Meteo retornou uma resposta JSON inválida.",
        ) from None

    try:
        current = _finite_number(payload["current"]["temperature_2m"], "temperatura")
        daily = payload["daily"]
        dates = daily["time"]
        precipitation = daily["precipitation_sum"]
    except (KeyError, TypeError):
        raise HTTPException(
            status_code=502,
            detail="Open-Meteo retornou dados incompletos.",
        ) from None

    if not isinstance(dates, list) or not isinstance(precipitation, list):
        raise HTTPException(
            status_code=502,
            detail="Open-Meteo retornou dados diários inválidos.",
        )
    if len(dates) != len(precipitation):
        raise HTTPException(
            status_code=502,
            detail="Open-Meteo retornou séries diárias incompatíveis.",
        )

    optional_daily = {}
    for field in (
        "temperature_2m_mean",
        "temperature_2m_min",
        "temperature_2m_max",
        "wind_speed_10m_max",
        "weather_code",
    ):
        series = daily.get(field)
        if series is not None and (
            not isinstance(series, list) or len(series) != len(dates)
        ):
            raise HTTPException(
                status_code=502,
                detail=f"Open-Meteo retornou uma série inválida para {field}.",
            )
        optional_daily[field] = series
    wind = payload["current"].get("wind_speed_10m")
    current_wind = (
        _finite_number(wind, "velocidade do vento atual") if wind is not None else None
    )
    humidity = payload["current"].get("relative_humidity_2m")
    current_humidity = (
        _finite_number(humidity, "umidade relativa atual")
        if humidity is not None
        else None
    )
    if current_humidity is not None and not 0 <= current_humidity <= 100:
        raise HTTPException(status_code=502, detail="Umidade relativa inválida.")
    current_code = _weather_code(payload["current"].get("weather_code"))
    is_day = payload["current"].get("is_day")
    if is_day is not None and (type(is_day) is not int or is_day not in (0, 1)):
        raise HTTPException(status_code=502, detail="Indicador dia/noite inválido.")

    history: list[DailyRain] = []
    forecast: list[DailyRain] = []
    history_start = reference - timedelta(days=30)
    forecast_end = reference + timedelta(days=7)
    for index, (raw_date, raw_rain) in enumerate(zip(dates, precipitation)):
        try:
            day = date.fromisoformat(raw_date)
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=502,
                detail="Open-Meteo retornou uma data diária inválida.",
            ) from None

        if history_start <= day < reference or reference <= day < forecast_end:
            rainfall = _finite_number(raw_rain, "precipitação diária")
            temperature_series = optional_daily["temperature_2m_mean"]
            min_series = optional_daily["temperature_2m_min"]
            max_series = optional_daily["temperature_2m_max"]
            wind_series = optional_daily["wind_speed_10m_max"]
            code_series = optional_daily["weather_code"]
            temperature = temperature_series[index] if temperature_series else None
            minimum = min_series[index] if min_series else None
            maximum = max_series[index] if max_series else None
            wind = wind_series[index] if wind_series else None
            item = DailyRain(
                date=day,
                precipitation_mm=rainfall,
                temperature_mean_c=(
                    _finite_number(temperature, "temperatura média diária")
                    if temperature is not None else None
                ),
                temperature_min_c=(
                    _finite_number(minimum, "temperatura mínima diária")
                    if minimum is not None else None
                ),
                temperature_max_c=(
                    _finite_number(maximum, "temperatura máxima diária")
                    if maximum is not None else None
                ),
                wind_speed_max_kmh=(
                    _finite_number(wind, "vento máximo diário")
                    if wind is not None else None
                ),
                weather_code=_weather_code(code_series[index] if code_series else None),
            )
            if day < reference:
                history.append(item)
            else:
                forecast.append(item)

    expected_history = {history_start + timedelta(days=offset) for offset in range(30)}
    expected_forecast = {reference + timedelta(days=offset) for offset in range(7)}
    if (
        len(history) != 30
        or len(forecast) != 7
        or {item.date for item in history} != expected_history
        or {item.date for item in forecast} != expected_forecast
    ):
        raise HTTPException(
            status_code=502,
            detail="Open-Meteo não retornou os 30 dias históricos e 7 dias previstos.",
        )

    history.sort(key=lambda item: item.date)
    forecast.sort(key=lambda item: item.date)
    return WeatherSummary(
        reference_date=reference,
        temperature_current_c=current,
        wind_speed_current_kmh=current_wind,
        humidity_current_percent=current_humidity,
        weather_code_current=current_code,
        is_day=bool(is_day) if is_day is not None else None,
        rainfall_last_30d_mm=round(
            sum(item.precipitation_mm for item in history), 2
        ),
        rainfall_next_7d_mm=round(
            sum(item.precipitation_mm for item in forecast), 2
        ),
        daily_history=history,
        daily_forecast=forecast,
    )
