"""Regras simuladas de risco climatico por apolice."""

from math import isfinite


def classificar_temperatura(temperatura: float, limite_maximo: float) -> str:
    """Classifica uma temperatura em relacao ao limite maximo simulado.

    Args:
        temperatura: Temperatura atual ou maxima diaria prevista em graus Celsius.
        limite_maximo: Limite maximo simulado da apolice em graus Celsius.

    Returns:
        Normal, Alerta ou Critico.

    Raises:
        ValueError: Se um dos valores nao for finito ou o limite for invalido.
    """
    if not (isfinite(temperatura) and isfinite(limite_maximo)) or limite_maximo <= 27:
        raise ValueError("Temperatura ou limite maximo invalido.")
    if temperatura <= 27:
        return "Normal"
    if temperatura <= limite_maximo:
        return "Alerta"
    return "Crítico"


def classificar_precipitacao(precipitacao: float, limite_minimo: float) -> str:
    """Classifica precipitacao semanal prevista ou diaria pelo limite simulado.

    Args:
        precipitacao: Precipitacao prevista em milimetros para o periodo.
        limite_minimo: Limite minimo simulado em milimetros.

    Returns:
        Normal, Alerta ou Critico.

    Raises:
        ValueError: Se um dos valores for invalido ou nao finito.
    """
    if not (isfinite(precipitacao) and isfinite(limite_minimo)) or not (
        precipitacao >= 0 and 0 < limite_minimo < 15
    ):
        raise ValueError("Precipitacao ou limite minimo invalido.")
    if precipitacao < limite_minimo:
        return "Crítico"
    if precipitacao <= 15:
        return "Alerta"
    return "Normal"


def combinar_riscos(temperatura: str, precipitacao: str) -> tuple[str, float]:
    """Combina classificacoes pelo pior risco e informa o fator simulado.

    Args:
        temperatura: Classificacao termica.
        precipitacao: Classificacao de precipitacao.

    Returns:
        Pior classificacao e fator simulado de zero, dez ou vinte por cento.

    Raises:
        ValueError: Se alguma classificacao for desconhecida.
    """
    fatores = {"Normal": 0.0, "Alerta": 0.1, "Crítico": 0.2}
    if temperatura not in fatores or precipitacao not in fatores:
        raise ValueError("Classificacao de risco invalida.")
    nivel = max((temperatura, precipitacao), key=fatores.__getitem__)
    return nivel, fatores[nivel]


def avaliar_risco(
    temperatura: float, precipitacao: float, limite_maximo: float, limite_minimo: float
) -> tuple[str, str, str, float]:
    """Classifica clima e retorna o pior risco e o fator simulado.

    Args:
        temperatura: Temperatura atual em graus Celsius.
        precipitacao: Precipitacao prevista em milimetros.
        limite_maximo: Limite maximo de temperatura da apolice.
        limite_minimo: Limite minimo de precipitacao da apolice.

    Returns:
        Classificacoes de temperatura e chuva, pior risco e fator simulado.

    Raises:
        ValueError: Se os dados ou limites forem invalidos.
    """
    status_t = classificar_temperatura(temperatura, limite_maximo)
    status_p = classificar_precipitacao(precipitacao, limite_minimo)
    nivel, fator = combinar_riscos(status_t, status_p)
    return status_t, status_p, nivel, fator
