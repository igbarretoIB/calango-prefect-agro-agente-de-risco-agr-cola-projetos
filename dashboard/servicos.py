"""Preparacao dos dados climaticos e estatisticos apresentados no painel."""

from datetime import date
from pathlib import Path

import requests

from src.indicadores import produtividade, referencia_estadual
from src.municipios import Municipio


def consultar_clima(cidade: Municipio, api_url: str) -> dict:
    """Consulta a API meteorologica existente para uma cidade cadastrada.

    Args:
        cidade: Municipio com coordenadas de referencia.
        api_url: URL base da API interna do projeto anterior.

    Returns:
        Resposta meteorologica validada pela API.

    Raises:
        requests.RequestException: Se a API nao estiver acessivel.
        ValueError: Se a resposta nao for um objeto JSON.
    """
    response = requests.get(
        f"{api_url.rstrip('/')}/v1/weather",
        params={"latitude": cidade.latitude, "longitude": cidade.longitude},
        timeout=(5, 35),
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("A API climatica retornou um formato invalido.")
    return payload


def montar_contexto(
    cidade: Municipio, cultura: str, clima: dict, database: Path
) -> dict:
    """Combina ultimo dia completo, climatologia estadual e rendimentos.

    Args:
        cidade: Municipio selecionado.
        cultura: Cultura estadual selecionada.
        clima: Resposta da API meteorologica.
        database: Caminho da base local.

    Returns:
        Contexto rastreavel para o painel e o agente.

    Raises:
        ValueError: Se nao houver historico diario para comparar.
    """
    history = clima["daily_history"]
    if not history:
        raise ValueError("A API climatica nao retornou historico diario.")
    dia = history[-1]
    reference = referencia_estadual(
        cidade.uf, date.fromisoformat(dia["date"]), database
    )
    yields = produtividade(cidade.uf, cultura, database)
    positive = [
        row["rendimento"]
        for row in yields
        if row["rendimento"] is not None and row["rendimento"] > 0
    ]
    return {
        "municipio": cidade.nome,
        "codigo_ibge": cidade.codigo_ibge,
        "uf": cidade.uf,
        "cultura": cultura,
        "clima": clima,
        "dia_comparado": dia,
        "referencia_estadual": reference,
        "produtividade_anual": yields,
        "produtividade_media_estadual": sum(positive) / len(positive)
        if positive
        else None,
        "produtividade_anos_validos": len(positive),
        "produtividade_unidade": yields[0]["unidade"] if yields else None,
        "metodologia": (
            "Climatologia TerraClimate 1975-2024: media simples dos municipios da UF. "
            "Chuva diaria de referencia = chuva mensal historica dividida pelo numero de dias do mes. "
            "Rendimento = media simples dos anos disponiveis com valores positivos; "
            "nao e previsao ou medicao municipal."
        ),
    }


def desvio(valor: float | None, referencia: float | None, unidade: str) -> str:
    """Descreve a diferenca entre observacao e referencia.

    Args:
        valor: Valor diario observado.
        referencia: Referencia climatica calculada.
        unidade: Unidade para exibicao.

    Returns:
        Mensagem de comparacao ou indisponibilidade.
    """
    if valor is None or referencia is None:
        return "Dados insuficientes para comparação."
    diferenca = valor - referencia
    if abs(diferenca) < 0.005:
        return f"Na média ({referencia:.2f} {unidade})."
    sentido = "acima" if diferenca > 0 else "abaixo"
    return f"{abs(diferenca):.2f} {unidade} {sentido} da referência ({referencia:.2f} {unidade})."
