"""Importacao das fontes locais para a base analitica SQLite."""

import argparse
import csv
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from math import isfinite
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
CLIMATE_CSV = (
    ROOT
    / "clima_municipios_brasileiros-main"
    / "clima_municipios_brasileiros-main"
    / "clima_historico_municipal.csv"
)
PRODUCTIVITY_DIR = ROOT / "Produtividade_por estado"
MONTHS = (
    "jan",
    "fev",
    "mar",
    "abr",
    "mai",
    "jun",
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
)
STATES = {
    "Acre": "AC",
    "Alagoas": "AL",
    "Amapá": "AP",
    "Amazonas": "AM",
    "Bahia": "BA",
    "Ceará": "CE",
    "Distrito Federal": "DF",
    "Espírito Santo": "ES",
    "Goiás": "GO",
    "Maranhão": "MA",
    "Mato Grosso": "MT",
    "Mato Grosso do Sul": "MS",
    "Minas Gerais": "MG",
    "Pará": "PA",
    "Paraíba": "PB",
    "Paraná": "PR",
    "Pernambuco": "PE",
    "Piauí": "PI",
    "Rio de Janeiro": "RJ",
    "Rio Grande do Norte": "RN",
    "Rio Grande do Sul": "RS",
    "Rondônia": "RO",
    "Roraima": "RR",
    "Santa Catarina": "SC",
    "São Paulo": "SP",
    "Sergipe": "SE",
    "Tocantins": "TO",
}


def create_schema(connection: sqlite3.Connection) -> None:
    """Cria as tabelas analiticas quando ainda nao existem.

    Args:
        connection: Conexao SQLite onde as tabelas serao criadas.
    """
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS municipios_referencia (
            codigo_ibge INTEGER PRIMARY KEY,
            nome TEXT NOT NULL,
            uf TEXT NOT NULL,
            periodo_inicio INTEGER NOT NULL,
            periodo_fim INTEGER NOT NULL,
            fonte TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS clima_mensal (
            codigo_ibge INTEGER NOT NULL REFERENCES municipios_referencia(codigo_ibge),
            mes INTEGER NOT NULL CHECK(mes BETWEEN 1 AND 12),
            temperatura_c REAL,
            precipitacao_mm REAL,
            PRIMARY KEY (codigo_ibge, mes)
        );
        CREATE TABLE IF NOT EXISTS produtividade_estadual (
            ano INTEGER NOT NULL,
            uf TEXT NOT NULL,
            cultura TEXT NOT NULL,
            rendimento REAL,
            unidade TEXT NOT NULL,
            PRIMARY KEY (ano, uf, cultura)
        );
        """
    )


def optional_number(value: object) -> float | None:
    """Converte valores numericos e simbolos das fontes.

    Args:
        value: Valor numerico ou simbolo presente na fonte.

    Returns:
        Numero convertido ou None para valores indisponiveis.

    Raises:
        ValueError: Se o valor nao for um numero finito nem simbolo conhecido.
    """
    if value is None or value in ("", "..", "...", "X"):
        return None
    if value == "-":
        return 0.0
    if isinstance(value, bool):
        raise ValueError(f"Valor numerico invalido: {value!r}")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Valor numerico invalido: {value!r}") from exc
    if not isfinite(number):
        raise ValueError(f"Valor numerico nao finito: {value!r}")
    return number


def yield_unit(culture: str) -> str:
    """Identifica a unidade de rendimento conforme as notas das planilhas.

    Args:
        culture: Nome da cultura na fonte.

    Returns:
        Unidade do rendimento.

    Raises:
        ValueError: Se houver uma unidade especial desconhecida.
    """
    if culture == "Abacaxi*":
        return "frutos/ha"
    if "*" in culture:
        raise ValueError(f"Unidade especial desconhecida para {culture}.")
    return "kg/ha"


def import_climate(connection: sqlite3.Connection, path: Path) -> int:
    """Importa municipios e climatologia mensal para uma conexao existente.

    Args:
        connection: Conexao SQLite usada na importacao.
        path: Caminho do CSV climatico.

    Returns:
        Quantidade de municipios importados.

    Raises:
        ValueError: Se a fonte estiver vazia ou contiver valores invalidos.
    """
    count = 0
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            code = int(row["codigo_ibge"])
            connection.execute(
                "INSERT INTO municipios_referencia VALUES (?, ?, ?, ?, ?, ?)",
                (
                    code,
                    row["nome_municipio"],
                    row["uf"],
                    int(row["periodo_inicio"]),
                    int(row["periodo_fim"]),
                    row["fonte_clima"],
                ),
            )
            for month, suffix in enumerate(MONTHS, 1):
                connection.execute(
                    "INSERT INTO clima_mensal VALUES (?, ?, ?, ?)",
                    (
                        code,
                        month,
                        optional_number(row[f"temp_media_{suffix}"]),
                        optional_number(row[f"ppt_{suffix}"]),
                    ),
                )
            count += 1
    if not count:
        raise ValueError(f"A fonte climatica esta vazia: {path}")
    return count


def productivity_rows(
    path: Path, year: int
) -> Iterator[tuple[int, str, str, float | None, str]]:
    """Le os rendimentos estaduais de uma planilha anual.

    Args:
        path: Caminho da planilha XLSX.
        year: Ano dos dados, que determina a organizacao das abas.

    Yields:
        Tuplas com ano, UF, cultura, rendimento e unidade.

    Raises:
        ValueError: Se os cabecalhos ou valores forem invalidos.
    """
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet in workbook:
            if sheet.title == "Notas":
                continue
            rows = sheet.iter_rows(values_only=True)
            header = [next(rows) for _ in range(5)]
            if year == 2024:
                label = header[2][0]
                prefix = "Produto das lavouras temporárias - "
                if not isinstance(label, str) or not label.startswith(prefix):
                    raise ValueError(
                        f"Cabecalho de cultura invalido: {path}, {sheet.title}"
                    )
                culture = label[len(prefix) :].strip()
                for row in rows:
                    state = row[0].strip() if isinstance(row[0], str) else ""
                    if state in STATES and culture != "Total":
                        yield (
                            year,
                            STATES[state],
                            culture,
                            optional_number(row[4]),
                            yield_unit(culture),
                        )
            else:
                label = header[1][0]
                prefix = "Brasil, Grande Região e Unidade da Federação - "
                if not isinstance(label, str) or not label.startswith(prefix):
                    raise ValueError(
                        f"Cabecalho de estado invalido: {path}, {sheet.title}"
                    )
                state = label[len(prefix) :].strip()
                if state not in STATES:
                    continue
                for row in rows:
                    culture = row[0].strip() if isinstance(row[0], str) else ""
                    if (
                        not culture
                        or culture == "Total"
                        or culture.startswith("Fonte:")
                    ):
                        continue
                    yield (
                        year,
                        STATES[state],
                        culture,
                        optional_number(row[4]),
                        yield_unit(culture),
                    )
    finally:
        workbook.close()


def rebuild_database(
    database: Path, climate: Path = CLIMATE_CSV, productivity: Path = PRODUCTIVITY_DIR
) -> tuple[int, int]:
    """Substitui atomicamente os dados analiticos importados.

    Args:
        database: Caminho da base SQLite.
        climate: Caminho do CSV climatico.
        productivity: Diretorio das planilhas anuais.

    Returns:
        Quantidades de municipios e registros de produtividade importados.

    Raises:
        ValueError: Se algum ano nao tiver registros estaduais.
    """
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        create_schema(connection)
        with connection:
            connection.execute("DELETE FROM clima_mensal")
            connection.execute("DELETE FROM municipios_referencia")
            connection.execute("DELETE FROM produtividade_estadual")
            municipalities = import_climate(connection, climate)
            count = 0
            for year in (2023, 2024, 2025):
                year_count = 0
                for row in productivity_rows(productivity / f"{year}.xlsx", year):
                    connection.execute(
                        "INSERT INTO produtividade_estadual VALUES (?, ?, ?, ?, ?)", row
                    )
                    count += 1
                    year_count += 1
                if not year_count:
                    raise ValueError(f"Nenhum dado estadual encontrado para {year}.")
    return municipalities, count


def main() -> None:
    """Executa a importacao a partir dos argumentos da linha de comando."""
    parser = argparse.ArgumentParser(
        description="Cria a base analitica do Calango Agro."
    )
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "calango.sqlite3")
    args = parser.parse_args()
    municipalities, yields = rebuild_database(args.db)
    print(f"Base criada: {args.db.resolve()}")
    print(f"Municipios: {municipalities}; registros estaduais anuais: {yields}.")


if __name__ == "__main__":
    main()
