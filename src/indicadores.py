"""Consultas e comparacoes descritivas das fontes locais."""

import calendar
from contextlib import closing
from datetime import date
from pathlib import Path

from src.municipios import DATABASE, abrir_base


def culturas(uf: str, path: Path = DATABASE) -> list[str]:
    """Lista culturas estaduais com rendimento positivo em algum dos tres anos.

    Args:
        uf: Sigla da unidade federativa.
        path: Caminho da base.

    Returns:
        Nomes das culturas disponiveis.
    """
    with closing(abrir_base(path)) as connection:
        rows = connection.execute(
            """SELECT DISTINCT cultura FROM produtividade_estadual
               WHERE uf = ? AND rendimento > 0 ORDER BY cultura""",
            (uf,),
        ).fetchall()
    return [row["cultura"] for row in rows]


def produtividade(uf: str, cultura: str, path: Path = DATABASE) -> list[dict]:
    """Retorna rendimentos anuais sem substituir ausencias por valores.

    Args:
        uf: Sigla da unidade federativa.
        cultura: Nome da cultura na fonte.
        path: Caminho da base.

    Returns:
        Registros anuais de rendimento e unidade.
    """
    with closing(abrir_base(path)) as connection:
        rows = connection.execute(
            """SELECT ano, rendimento, unidade FROM produtividade_estadual
               WHERE uf = ? AND cultura = ? ORDER BY ano""",
            (uf, cultura),
        ).fetchall()
    return [dict(row) for row in rows]


def referencia_estadual(uf: str, dia: date, path: Path = DATABASE) -> dict:
    """Calcula a media nao ponderada dos municipios da UF para o mes.

    Args:
        uf: Sigla da unidade federativa.
        dia: Dia de comparacao; determina mes e duracao do mes.
        path: Caminho da base.

    Returns:
        Medias mensais estaduais e precipitacao diaria proporcional em mm.
    """
    with closing(abrir_base(path)) as connection:
        row = connection.execute(
            """SELECT AVG(c.temperatura_c) AS temperatura_c,
                      AVG(c.precipitacao_mm) AS precipitacao_mensal_mm,
                      COUNT(c.temperatura_c) AS municipios_temperatura,
                      COUNT(c.precipitacao_mm) AS municipios_precipitacao
               FROM clima_mensal c JOIN municipios_referencia m
                    ON m.codigo_ibge = c.codigo_ibge
               WHERE m.uf = ? AND c.mes = ?""",
            (uf, dia.month),
        ).fetchone()
    result = dict(row)
    rainfall = result["precipitacao_mensal_mm"]
    result["precipitacao_diaria_mm"] = (
        rainfall / calendar.monthrange(dia.year, dia.month)[1]
        if rainfall is not None
        else None
    )
    return result
