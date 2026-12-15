"""Testes HTTP das interacoes principais do painel Dash."""

import json
import sqlite3
from contextlib import closing
from datetime import date, timedelta

import pytest
import requests
import httpx
from groq import NotFoundError
from shapely.geometry import MultiPolygon, Polygon

from dashboard.app import (
    condicao_climatica,
    criar_app,
    grafico_mapa,
    main,
    mapa_nasa_html,
    previsao_semana,
)
from src.dataset import create_schema
from src.carteira import registrar_seguro
from src.municipios import MUNICIPIO_PADRAO, cadastrar


@pytest.fixture
def painel(tmp_path, monkeypatch):
    """Cria um painel com base e servicos meteorologicos controlados.

    Args:
        tmp_path: Diretorio temporario do pytest.
        monkeypatch: Fixture para substituir servicos externos.

    Returns:
        Cliente HTTP da aplicacao.
    """
    path = tmp_path / "painel.sqlite"
    with closing(sqlite3.connect(path)) as connection, connection:
        create_schema(connection)
        connection.execute(
            "INSERT INTO municipios_referencia VALUES (1, 'Cidade A', 'MG', 1975, 2024, 'TerraClimate')"
        )
        connection.execute("INSERT INTO clima_mensal VALUES (1, 2, 22, 290)")
        connection.execute(
            "INSERT INTO produtividade_estadual VALUES (2024, 'MG', 'Soja', 3000, 'kg/ha')"
        )
    clima = {
        "reference_date": "2024-02-02",
        "temperature_current_c": 23,
        "wind_speed_current_kmh": 8,
        "humidity_current_percent": 65,
        "weather_code_current": 0,
        "is_day": False,
        "rainfall_last_30d_mm": 80,
        "rainfall_next_7d_mm": 12,
        "daily_history": [
            {"date": "2024-02-01", "precipitation_mm": 5, "temperature_mean_c": 24}
        ],
        "daily_forecast": [
            {
                "date": (date(2024, 2, 2) + timedelta(days=offset)).isoformat(),
                "precipitation_mm": 2,
                "temperature_mean_c": 22,
                "temperature_min_c": 18,
                "temperature_max_c": 27,
                "wind_speed_max_kmh": 10,
                "weather_code": 61,
            }
            for offset in range(7)
        ],
    }
    monkeypatch.setattr(
        "dashboard.app.executar_cadastro",
        lambda codigo, uf, cultura, database: registrar_seguro(
            codigo, uf, cultura, -19.0, -43.0, database
        ),
    )
    monkeypatch.setattr(
        "dashboard.app.centroide_geobr", lambda codigo, uf: (-19.5, -43.5)
    )
    monkeypatch.setattr(
        "dashboard.app.limite_geobr",
        lambda codigo, uf: Polygon([(-44, -20), (-43, -20), (-43, -19)]),
    )
    monkeypatch.setattr("dashboard.app.consultar_clima", lambda cidade, api_url: clima)
    app = criar_app(path)
    return app.server.test_client()


@pytest.fixture
def painel_cadastrado(painel, tmp_path):
    """Cria um seguro para testar conversas de uma selecao cadastrada."""
    registrar_seguro(1, "MG", "Soja", -19.0, -43.0, tmp_path / "painel.sqlite")
    return painel


def test_cadastro_e_carregamento_do_painel(painel, monkeypatch, tmp_path):
    """Cadastra uma cidade e gera os dados do painel sem chamadas externas.

    Args:
        painel: Cliente HTTP com base temporaria.
        monkeypatch: Fixture para substituir a chamada ao fluxo.
        tmp_path: Diretorio temporario com a base de testes.
    """
    layout = painel.get("/_dash-layout")
    assert layout.status_code == 200
    assert layout.get_data(as_text=True).count("LangSmith") == 2
    assert '"buscar-cotacoes"' not in layout.get_data(as_text=True)
    assert '"cotacoes-tabela"' not in layout.get_data(as_text=True)
    assert painel.get("/assets/estilo.css").status_code == 200
    assert painel.get("/assets/logo_calango_agro.png").status_code == 200
    registration = painel.post(
        "/_dash-update-component",
        json={
            "output": "..cadastro-status.children...cadastro-versao.data..",
            "outputs": [
                {"id": "cadastro-status", "property": "children"},
                {"id": "cadastro-versao", "property": "data"},
            ],
            "inputs": [{"id": "cadastrar", "property": "n_clicks", "value": 1}],
            "state": [
                {"id": "cadastro-uf", "property": "value", "value": "MG"},
                {"id": "cadastro-cidade", "property": "value", "value": 1},
                {"id": "cadastro-cultura", "property": "value", "value": "Soja"},
                {"id": "cadastro-versao", "property": "data", "value": 0},
            ],
            "changedPropIds": ["cadastrar.n_clicks"],
        },
    )
    assert registration.status_code == 200
    assert "sucesso" in registration.json["response"]["cadastro-status"]["children"]
    result = painel.post(
        "/_dash-update-component",
        json={
            "output": "..dados.children...contexto.data...contexto-relatorio.data..",
            "outputs": [
                {"id": "dados", "property": "children"},
                {"id": "contexto", "property": "data"},
                {"id": "contexto-relatorio", "property": "data"},
            ],
            "inputs": [
                {"id": "filtro-cidade", "property": "value", "value": 1},
                {"id": "filtro-cultura", "property": "value", "value": "Soja"},
                {"id": "atualizar", "property": "n_clicks", "value": 0},
                {"id": "cadastro-versao", "property": "data", "value": 1},
            ],
            "state": [],
            "changedPropIds": ["filtro-cidade.value"],
        },
    )
    assert result.status_code == 200
    context = result.json["response"]["contexto"]["data"]
    assert context["municipio"] == "Cidade A"
    assert context["produtividade_media_estadual"] == 3000
    assert context["referencia_estadual"]["precipitacao_diaria_mm"] == 10
    conteudo = json.dumps(result.json["response"]["dados"], ensure_ascii=False)
    for graph in (
        "grafico-mapa",
        "grafico-clima",
        "grafico-vento",
        "grafico-produtividade",
    ):
        assert graph in conteudo
    assert "2024-02-02" in conteudo
    assert "Alertas de risco simulados" in conteudo
    secoes = result.json["response"]["dados"]["children"]["props"]["children"]
    indice_desvio = next(
        indice
        for indice, secao in enumerate(secoes)
        if "Indicadores de desvio" in json.dumps(secao, ensure_ascii=False)
    )
    assert "Alertas de risco simulados" in json.dumps(
        secoes[indice_desvio + 1], ensure_ascii=False
    )
    assert "Chuva diária prevista" in conteudo
    assert "3000" in conteudo
    assert "Hoje · sexta-feira" in conteudo
    assert "quinta-feira" in conteudo
    assert "Umidade atual: 65.0 %" in conteudo
    assert "Mín. 18.0 °C" in conteudo
    assert "Máx. 27.0 °C" in conteudo
    assert "Céu limpo" in conteudo
    assert "Chuva" in conteudo
    assert conteudo.count('"className": "weather-card') == 7
    token = result.json["response"]["contexto-relatorio"]["data"]
    monkeypatch.setenv("PREFECT_API_URL", "http://prefect-teste/api")
    monkeypatch.setenv("GROQ_API_KEY", "credencial-de-teste")
    capturado = {}

    def fluxo_falso(snapshot, figuras):
        capturado["snapshot"] = snapshot
        capturado["figuras"] = figuras
        return b"%PDF-1.4 teste"

    monkeypatch.setattr("dashboard.app.executar_fluxo", fluxo_falso)

    def baixar(assinatura, codigo=1):
        return painel.post(
            "/_dash-update-component",
            json={
                "output": "..download-relatorio.data...relatorio-status.children..",
                "outputs": [
                    {"id": "download-relatorio", "property": "data"},
                    {"id": "relatorio-status", "property": "children"},
                ],
                "inputs": [
                    {"id": "gerar-relatorio", "property": "n_clicks", "value": 1}
                ],
                "state": [
                    {
                        "id": "contexto-relatorio",
                        "property": "data",
                        "value": assinatura,
                    },
                    {"id": "filtro-cidade", "property": "value", "value": codigo},
                    {"id": "filtro-cultura", "property": "value", "value": "Soja"},
                    {"id": "filtro-uf", "property": "value", "value": "MG"},
                ],
                "changedPropIds": ["gerar-relatorio.n_clicks"],
            },
        )

    assert (
        "inválidos"
        in baixar(token + "alterado").json["response"]["relatorio-status"]["children"]
    )
    assert (
        "Aguarde"
        in baixar(token, codigo=2).json["response"]["relatorio-status"]["children"]
    )
    relatorio = baixar(token)
    assert relatorio.status_code == 200
    assert relatorio.json["response"]["download-relatorio"]["data"][
        "filename"
    ].endswith(".pdf")
    assert capturado["snapshot"]["contexto"]["municipio"] == "Cidade A"
    assert capturado["snapshot"]["apolice"]["cultura"] == "Soja"
    assert "apolice" not in capturado["snapshot"]["contexto"]
    assert "cotacoes" not in capturado["snapshot"]["contexto"]
    assert len(capturado["figuras"]) == 4
    assert "latitude" not in capturado["snapshot"]["contexto"]
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API", raising=False)
    assert (
        "Configure GROQ"
        in baixar(token).json["response"]["relatorio-status"]["children"]
    )
    monkeypatch.setenv("GROQ_API_KEY", "credencial-de-teste")

    def falhar(*args):
        raise RuntimeError("erro simulado")

    monkeypatch.setattr("dashboard.app.executar_fluxo", falhar)
    erro = baixar(token).json["response"]
    assert "download-relatorio" not in erro
    assert "Não foi possível gerar" in erro["relatorio-status"]["children"]
    with closing(sqlite3.connect(tmp_path / "painel.sqlite")) as connection, connection:
        connection.execute("DELETE FROM seguros_simulados")
    ausente = baixar(token).json["response"]
    assert "download-relatorio" not in ausente
    assert "Não há informação" in ausente["relatorio-status"]["children"]


@pytest.mark.parametrize(
    ("codigo", "noite", "esperado"),
    [(0, False, "☀️"), (0, True, "🌙"), (61, False, "🌧️"), (95, False, "⛈️")],
)
def test_condicao_climatica(codigo, noite, esperado):
    """Associa condicoes conhecidas a icones e diferencia dia de noite."""
    assert condicao_climatica(codigo, noite)[0] == esperado


def test_condicao_indisponivel():
    """Nao inventa uma condicao para codigos desconhecidos ou ausentes."""
    assert condicao_climatica(None) == ("—", "Condição indisponível")
    assert condicao_climatica(4) == ("—", "Condição indisponível")


def test_previsao_com_variaveis_ausentes():
    """Identifica a ausencia de condicao e temperaturas sem inventar valores."""
    secao = previsao_semana(
        {
            "reference_date": "2024-02-02",
            "temperature_current_c": 23,
            "daily_forecast": [{"date": "2024-02-02", "precipitation_mm": 0}],
        }
    )
    cartao = secao.children[1].children[0]
    textos = [elemento.children for elemento in cartao.children]
    assert "Condição indisponível" in textos
    assert "Mín. Indisponível" in textos
    assert "Umidade atual: Indisponível" in textos


def test_filtros_priorizam_padrao_mas_preservam_escolhas(tmp_path):
    """Seleciona Luiziânia ao abrir e respeita os demais municipios cadastrados."""
    path = tmp_path / "padrao.sqlite"
    with closing(sqlite3.connect(path)) as connection, connection:
        create_schema(connection)
        connection.executemany(
            "INSERT INTO municipios_referencia VALUES (?, ?, ?, 1975, 2024, 'TerraClimate')",
            [
                (MUNICIPIO_PADRAO, "Luiziânia", "SP"),
                (2, "Adamantina", "SP"),
                (3, "Cidade A", "MG"),
            ],
        )
    for codigo in (MUNICIPIO_PADRAO, 2, 3):
        cadastrar(codigo, -21, -50, path)
    client = criar_app(path).server.test_client()

    def filtros(uf, selecionada):
        return client.post(
            "/_dash-update-component",
            json={
                "output": "..filtro-cidade.options...filtro-cidade.value..",
                "outputs": [
                    {"id": "filtro-cidade", "property": "options"},
                    {"id": "filtro-cidade", "property": "value"},
                ],
                "inputs": [
                    {"id": "filtro-uf", "property": "value", "value": uf},
                    {"id": "cadastro-versao", "property": "data", "value": 0},
                ],
                "state": [
                    {"id": "filtro-cidade", "property": "value", "value": selecionada}
                ],
                "changedPropIds": ["filtro-uf.value"],
            },
        ).json["response"]["filtro-cidade"]["value"]

    def estado(selecionada):
        return client.post(
            "/_dash-update-component",
            json={
                "output": "..filtro-uf.options...filtro-uf.value..",
                "outputs": [
                    {"id": "filtro-uf", "property": "options"},
                    {"id": "filtro-uf", "property": "value"},
                ],
                "inputs": [{"id": "cadastro-versao", "property": "data", "value": 0}],
                "state": [
                    {"id": "filtro-uf", "property": "value", "value": selecionada}
                ],
                "changedPropIds": ["cadastro-versao.data"],
            },
        ).json["response"]["filtro-uf"]["value"]

    assert estado(None) == "SP"
    assert estado("MG") == "MG"
    assert filtros("SP", None) == MUNICIPIO_PADRAO
    assert filtros("SP", 2) == 2
    assert filtros("MG", MUNICIPIO_PADRAO) == 3


def test_atualizar_clima_usa_cidade_selecionada(tmp_path, monkeypatch):
    """Atualiza mapa, clima e contexto ao trocar de municipio e clicar no botao."""
    path = tmp_path / "troca.sqlite"
    with closing(sqlite3.connect(path)) as connection, connection:
        create_schema(connection)
        connection.executemany(
            "INSERT INTO municipios_referencia VALUES (?, ?, ?, 1975, 2024, 'TerraClimate')",
            [(1, "Cidade A", "SP"), (2, "Cidade B", "MG")],
        )
        connection.executemany(
            "INSERT INTO clima_mensal VALUES (?, 2, 22, 290)", [(1,), (2,)]
        )
        connection.executemany(
            "INSERT INTO produtividade_estadual VALUES (2024, ?, 'Soja', ?, 'kg/ha')",
            [("SP", 3000), ("MG", 4000)],
        )
    cadastrar(1, -21, -50, path)
    cadastrar(2, -19, -43, path)
    consultas = []

    def clima_cidade(cidade, api_url):
        consultas.append((cidade.codigo_ibge, cidade.latitude, cidade.longitude))
        temperatura = 20 if cidade.codigo_ibge == 1 else 30
        dia = {
            "date": "2024-02-02",
            "precipitation_mm": cidade.codigo_ibge,
            "temperature_mean_c": temperatura,
            "wind_speed_max_kmh": temperatura,
        }
        return {
            "reference_date": "2024-02-02",
            "temperature_current_c": temperatura,
            "rainfall_last_30d_mm": 80,
            "rainfall_next_7d_mm": 12,
            "daily_history": [dia],
            "daily_forecast": [dia],
        }

    monkeypatch.setattr("dashboard.app.consultar_clima", clima_cidade)
    monkeypatch.setattr(
        "dashboard.app.centroide_geobr",
        lambda codigo, uf: {1: (-21.1, -50.1), 2: (-19.1, -43.1)}[codigo],
    )
    monkeypatch.setattr(
        "dashboard.app.limite_geobr",
        lambda codigo, uf: Polygon(
            [(-50 - codigo, -21), (-49 - codigo, -21), (-49 - codigo, -20)]
        ),
    )
    client = criar_app(path).server.test_client()

    def atualizar(codigo, cliques):
        response = client.post(
            "/_dash-update-component",
            json={
                "output": "..dados.children...contexto.data...contexto-relatorio.data..",
                "outputs": [
                    {"id": "dados", "property": "children"},
                    {"id": "contexto", "property": "data"},
                    {"id": "contexto-relatorio", "property": "data"},
                ],
                "inputs": [
                    {"id": "filtro-cidade", "property": "value", "value": codigo},
                    {"id": "filtro-cultura", "property": "value", "value": "Soja"},
                    {"id": "atualizar", "property": "n_clicks", "value": cliques},
                    {"id": "cadastro-versao", "property": "data", "value": 0},
                ],
                "state": [],
                "changedPropIds": ["atualizar.n_clicks"],
            },
        )
        assert response.status_code == 200
        return response.json["response"]

    def localizar_grafico(elemento, grafico):
        if isinstance(elemento, dict):
            props = elemento.get("props", {})
            if props.get("id") == grafico:
                return props["figure"]
            for item in elemento.values():
                resultado = localizar_grafico(item, grafico)
                if resultado is not None:
                    return resultado
        elif isinstance(elemento, list):
            for item in elemento:
                resultado = localizar_grafico(item, grafico)
                if resultado is not None:
                    return resultado
        return None

    for codigo, latitude, longitude, temperatura, rendimento in (
        (1, -21, -50, 20, 3000),
        (2, -19, -43, 30, 4000),
    ):
        resultado = atualizar(codigo, codigo)
        contexto = resultado["contexto"]["data"]
        assert contexto["codigo_ibge"] == codigo
        assert contexto["clima"]["temperature_current_c"] == temperatura
        assert contexto["produtividade_media_estadual"] == rendimento
        assert resultado["contexto-relatorio"]["data"]
        dados = resultado["dados"]
        resposta_mapa = client.post(
            "/_dash-update-component",
            json={
                "output": "..grafico-mapa.style...grafico-mapa.figure...mapa-alternativo.children...mapa-status.children...mapa-fonte.children..",
                "outputs": [
                    {"id": "grafico-mapa", "property": "style"},
                    {"id": "grafico-mapa", "property": "figure"},
                    {"id": "mapa-alternativo", "property": "children"},
                    {"id": "mapa-status", "property": "children"},
                    {"id": "mapa-fonte", "property": "children"},
                ],
                "inputs": [
                    {"id": "mapa-tipo", "property": "value", "value": "osm"},
                    {"id": "filtro-cidade", "property": "value", "value": codigo},
                    {"id": "centralizar-mapa", "property": "n_clicks", "value": 0},
                ],
                "state": [],
                "changedPropIds": ["filtro-cidade.value"],
            },
        )
        assert resposta_mapa.status_code == 200
        mapa = resposta_mapa.json["response"]["grafico-mapa"]["figure"]
        clima = localizar_grafico(dados, "grafico-clima")
        vento = localizar_grafico(dados, "grafico-vento")
        produtividade = localizar_grafico(dados, "grafico-produtividade")
        assert mapa["layout"]["map"]["center"] == {
            "lat": latitude - 0.1,
            "lon": longitude - 0.1,
        }
        assert mapa["data"][1]["lon"][0] == -50 - codigo
        assert clima["data"][1]["y"] == [temperatura]
        assert vento["data"][0]["y"] == [temperatura]
        assert produtividade["data"][0]["y"] == [rendimento]
    assert consultas == [(1, -21, -50), (2, -19, -43)]


def test_satelites_e_mapa_respondem_a_selecao(painel, monkeypatch):
    """Usa o centroide tanto no mapa de ruas como no satelite."""
    painel.post(
        "/_dash-update-component",
        json={
            "output": "..cadastro-status.children...cadastro-versao.data..",
            "outputs": [
                {"id": "cadastro-status", "property": "children"},
                {"id": "cadastro-versao", "property": "data"},
            ],
            "inputs": [{"id": "cadastrar", "property": "n_clicks", "value": 1}],
            "state": [
                {"id": "cadastro-uf", "property": "value", "value": "MG"},
                {"id": "cadastro-cidade", "property": "value", "value": 1},
                {"id": "cadastro-cultura", "property": "value", "value": "Soja"},
                {"id": "cadastro-versao", "property": "data", "value": 0},
            ],
            "changedPropIds": ["cadastrar.n_clicks"],
        },
    )

    def selecionar(tipo, cliques=0):
        response = painel.post(
            "/_dash-update-component",
            json={
                "output": "..grafico-mapa.style...grafico-mapa.figure...mapa-alternativo.children...mapa-status.children...mapa-fonte.children..",
                "outputs": [
                    {"id": "grafico-mapa", "property": "style"},
                    {"id": "grafico-mapa", "property": "figure"},
                    {"id": "mapa-alternativo", "property": "children"},
                    {"id": "mapa-status", "property": "children"},
                    {"id": "mapa-fonte", "property": "children"},
                ],
                "inputs": [
                    {"id": "mapa-tipo", "property": "value", "value": tipo},
                    {"id": "filtro-cidade", "property": "value", "value": 1},
                    {
                        "id": "centralizar-mapa",
                        "property": "n_clicks",
                        "value": cliques,
                    },
                ],
                "state": [],
                "changedPropIds": ["mapa-tipo.value"],
            },
        )
        assert response.status_code == 200
        return response.json["response"]

    satelite_nasa = selecionar("nasa")
    assert satelite_nasa["grafico-mapa"]["style"] == {"display": "none"}
    assert not satelite_nasa["grafico-mapa"]["figure"]["data"]
    documento_nasa = satelite_nasa["mapa-alternativo"]["children"]["props"]["srcDoc"]
    assert "gibs.earthdata.nasa.gov" in documento_nasa
    assert "NASA Global Imagery Browse Services (GIBS)" in documento_nasa
    assert "Cidade A / MG" in documento_nasa
    assert '"type": "Polygon"' in documento_nasa
    assert "-19.5, -43.5" in documento_nasa
    assert '"zoom": 12' in documento_nasa
    assert "500 m" in satelite_nasa["mapa-status"]["children"]
    assert "2004" in satelite_nasa["mapa-status"]["children"]
    padrao = selecionar("osm")
    assert padrao["mapa-alternativo"]["children"] is None
    assert padrao["grafico-mapa"]["figure"]["data"][0]["lat"] == [-19.5]
    assert padrao["grafico-mapa"]["figure"]["data"][0]["lon"] == [-43.5]
    assert padrao["grafico-mapa"]["figure"]["data"][1]["mode"] == "lines"
    assert "Centroide" in padrao["mapa-fonte"]["children"]
    assert padrao["grafico-mapa"]["figure"]["layout"]["map"]["zoom"] == 12
    recentralizado = selecionar("osm", 1)
    assert recentralizado["grafico-mapa"]["figure"]["layout"]["uirevision"] == "1:1"
    assert recentralizado["grafico-mapa"]["figure"]["layout"]["map"]["center"] == {
        "lat": -19.5,
        "lon": -43.5,
    }

    def falhar(codigo, uf):
        raise OSError("malha indisponivel")

    monkeypatch.setattr("dashboard.app.centroide_geobr", falhar)
    indisponivel = selecionar("nasa")
    assert indisponivel["mapa-alternativo"]["children"] is None
    assert "malha municipal" in json.dumps(indisponivel, ensure_ascii=False)


def test_mapa_nasa_escape_e_limite_de_resolucao():
    """O Folium usa a camada correta e nao executa HTML do nome da cidade."""
    limite = Polygon([(-44, -20), (-43, -20), (-43, -19)])
    documento = mapa_nasa_html(-19, -43, "</script><script>alert(1)</script>", limite)
    assert "</script><script>alert(1)</script>" not in documento
    assert "&lt;/script&gt;" in documento
    assert "BlueMarble_NextGeneration" in documento
    assert "GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg" in documento
    assert '"maxNativeZoom": 8' in documento
    assert documento.index("L.tileLayer(") < documento.index('.on("tileerror"')


def test_mapa_traca_ilhas_e_recortes_internos():
    """Separa os aneis internos e os diferentes poligonos sem ligar suas bordas."""
    principal = Polygon(
        [(-44, -20), (-42, -20), (-42, -18), (-44, -20)],
        holes=[[(-43.8, -19.9), (-43.2, -19.9), (-43.2, -19.3), (-43.8, -19.9)]],
    )
    ilha = Polygon([(-41, -18), (-40, -18), (-40, -17), (-41, -18)])
    limite = MultiPolygon([principal, ilha])
    figura = grafico_mapa(-19, -43, "Cidade", limite=limite)
    linha = figura.data[1]
    assert list(linha.lon).count(None) == 3
    assert list(linha.lat).count(None) == 3
    assert list(linha.lon)[:4] == [-44, -42, -42, -44]
    assert list(linha.lat)[:4] == [-20, -20, -18, -20]
    assert figura.layout.showlegend is False
    documento = mapa_nasa_html(-19, -43, "Cidade", limite)
    assert '"type": "MultiPolygon"' in documento


def test_falha_climatica_preserva_mapa_e_produtividade(painel, monkeypatch):
    """Exibe erro explicito sem ocultar dados independentes da API."""
    painel.post(
        "/_dash-update-component",
        json={
            "output": "..cadastro-status.children...cadastro-versao.data..",
            "outputs": [
                {"id": "cadastro-status", "property": "children"},
                {"id": "cadastro-versao", "property": "data"},
            ],
            "inputs": [{"id": "cadastrar", "property": "n_clicks", "value": 1}],
            "state": [
                {"id": "cadastro-uf", "property": "value", "value": "MG"},
                {"id": "cadastro-cidade", "property": "value", "value": 1},
                {"id": "cadastro-cultura", "property": "value", "value": "Soja"},
                {"id": "cadastro-versao", "property": "data", "value": 0},
            ],
            "changedPropIds": ["cadastrar.n_clicks"],
        },
    )

    def falhar(*args):
        raise requests.ConnectionError("serviço indisponível")

    monkeypatch.setattr("dashboard.app.consultar_clima", falhar)
    result = painel.post(
        "/_dash-update-component",
        json={
            "output": "..dados.children...contexto.data...contexto-relatorio.data..",
            "outputs": [
                {"id": "dados", "property": "children"},
                {"id": "contexto", "property": "data"},
                {"id": "contexto-relatorio", "property": "data"},
            ],
            "inputs": [
                {"id": "filtro-cidade", "property": "value", "value": 1},
                {"id": "filtro-cultura", "property": "value", "value": "Soja"},
                {"id": "atualizar", "property": "n_clicks", "value": 0},
                {"id": "cadastro-versao", "property": "data", "value": 1},
            ],
            "state": [],
            "changedPropIds": ["filtro-cidade.value"],
        },
    )
    assert result.status_code == 200
    response = result.json["response"]
    conteudo = json.dumps(response["dados"], ensure_ascii=False)
    assert "API climática indisponível" in conteudo
    assert "grafico-mapa" in conteudo
    assert "3000" in conteudo
    assert response["contexto"]["data"] is None
    assert response["contexto-relatorio"]["data"] is None


def test_controles_exigem_combinacao_cadastrada(painel, tmp_path, monkeypatch):
    """Bloqueia controles e chamadas diretas para combinacoes nao cadastradas."""
    outputs = [
        {"id": "gerar-relatorio", "property": "disabled"},
        {"id": "pergunta", "property": "disabled"},
        {"id": "perguntar", "property": "disabled"},
        {"id": "limpar-chat", "property": "disabled"},
        {"id": "chat-modo", "property": "options"},
        {"id": "relatorio-disponibilidade", "property": "children"},
        {"id": "chat-disponibilidade", "property": "children"},
    ]

    def disponibilidade(
        uf="MG",
        codigo=1,
        cultura="Soja",
        contexto=None,
        token=None,
        pdf=False,
        chat=False,
    ):
        response = painel.post(
            "/_dash-update-component",
            json={
                "output": ".."
                + "...".join(f"{o['id']}.{o['property']}" for o in outputs)
                + "..",
                "outputs": outputs,
                "inputs": [
                    {"id": "filtro-uf", "property": "value", "value": uf},
                    {"id": "filtro-cidade", "property": "value", "value": codigo},
                    {"id": "filtro-cultura", "property": "value", "value": cultura},
                    {"id": "cadastro-versao", "property": "data", "value": 1},
                    {"id": "contexto", "property": "data", "value": contexto},
                    {"id": "contexto-relatorio", "property": "data", "value": token},
                    {"id": "relatorio-em-andamento", "property": "data", "value": pdf},
                    {"id": "chat-em-andamento", "property": "data", "value": chat},
                ],
                "state": [],
                "changedPropIds": ["filtro-cultura.value"],
            },
        )
        assert response.status_code == 200
        return response.json["response"]

    contexto = {"codigo_ibge": 1, "cultura": "Soja", "uf": "MG"}
    bloqueado = disponibilidade(contexto=contexto, token="token")
    assert bloqueado["gerar-relatorio"]["disabled"]
    assert bloqueado["pergunta"]["disabled"]
    assert bloqueado["perguntar"]["disabled"]
    assert all(opcao["disabled"] for opcao in bloqueado["chat-modo"]["options"])
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setattr(
        "dashboard.app.responder", lambda *args: pytest.fail("Nao deve chamar Groq.")
    )
    resposta = enviar_chat(painel, "Clima?", contexto, 1, "Soja")
    assert "Não há informação" in resposta.json["response"]["resposta"]["children"]

    registrar_seguro(1, "MG", "Soja", -19.0, -43.0, tmp_path / "painel.sqlite")
    liberado = disponibilidade(contexto=contexto, token="token")
    assert not liberado["gerar-relatorio"]["disabled"]
    assert not liberado["pergunta"]["disabled"]
    assert not liberado["perguntar"]["disabled"]
    assert all(not opcao["disabled"] for opcao in liberado["chat-modo"]["options"])
    assert disponibilidade(uf="SP", contexto=contexto, token="token")["pergunta"][
        "disabled"
    ]
    assert disponibilidade(cultura="Milho", contexto=contexto, token="token")[
        "pergunta"
    ]["disabled"]
    assert disponibilidade(codigo=None, contexto=contexto, token="token")["pergunta"][
        "disabled"
    ]
    assert disponibilidade(contexto=None, token=None)["gerar-relatorio"]["disabled"]
    assert disponibilidade(contexto=contexto, token="token", pdf=True)[
        "gerar-relatorio"
    ]["disabled"]
    assert disponibilidade(contexto=contexto, token="token", chat=True)["perguntar"][
        "disabled"
    ]


def enviar_chat(
    painel,
    pergunta,
    contexto,
    codigo,
    cultura,
    historico=None,
    gatilho="perguntar.n_clicks",
    modo="clima",
):
    """Envia um evento de conversa ao callback HTTP do painel."""
    return painel.post(
        "/_dash-update-component",
        json={
            "output": "..historico-chat.data...mensagens-chat.children...resposta.children...pergunta.value..",
            "outputs": [
                {"id": "historico-chat", "property": "data"},
                {"id": "mensagens-chat", "property": "children"},
                {"id": "resposta", "property": "children"},
                {"id": "pergunta", "property": "value"},
            ],
            "inputs": [
                {"id": "perguntar", "property": "n_clicks", "value": 1},
                {"id": "limpar-chat", "property": "n_clicks", "value": 1},
                {"id": "filtro-cidade", "property": "value", "value": codigo},
                {"id": "filtro-cultura", "property": "value", "value": cultura},
                {"id": "chat-modo", "property": "value", "value": modo},
            ],
            "state": [
                {"id": "pergunta", "property": "value", "value": pergunta},
                {"id": "contexto", "property": "data", "value": contexto},
                {"id": "historico-chat", "property": "data", "value": historico},
                {"id": "filtro-uf", "property": "value", "value": "MG"},
            ],
            "changedPropIds": [gatilho],
        },
    )


def test_chat_seguro_envia_conversa_ao_trace_simulado(painel_cadastrado, monkeypatch):
    """Encaminha pergunta, historico e resposta ficticios ao trace do seguro."""
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "chave-ficticia")
    monkeypatch.setenv("LANGSMITH_AGENT_ID", "calango-agro")
    monkeypatch.setenv("LANGSMITH_AGENT_ENVIRONMENT", "local")
    monkeypatch.delenv("LANGSMITH_PROJECT", raising=False)
    monkeypatch.delenv("LANGCHAIN_PROJECT", raising=False)
    monkeypatch.delenv("LANGCHAIN_SESSION", raising=False)
    eventos = []

    class ClienteFalso:
        def __init__(self, **kwargs):
            pass

        def create_run(self, **kwargs):
            eventos.append(("inicio", kwargs))

        def update_run(self, **kwargs):
            eventos.append(("fim", kwargs))

    monkeypatch.setattr("agente.rastreamento.Client", ClienteFalso)
    primeira = enviar_chat(
        painel_cadastrado, "Pergunta ficticia", None, 1, "Soja", modo="seguro"
    )
    historico = primeira.json["response"]["historico-chat"]["data"]
    segunda = enviar_chat(
        painel_cadastrado,
        "Segunda pergunta ficticia",
        None,
        1,
        "Soja",
        historico=historico,
        modo="seguro",
    )
    resposta = segunda.json["response"]["historico-chat"]["data"]["mensagens"][-1]
    assert eventos[2][1]["name"] == "calango-agro-seguro"
    assert eventos[2][1]["inputs"] == {
        "pergunta": "Segunda pergunta ficticia",
        "historico": historico["mensagens"],
    }
    assert eventos[3][1]["outputs"] == {"resposta": resposta["content"]}


def test_agente_nao_usa_contexto_de_outra_selecao(painel):
    """Impede enviar uma pergunta com contexto antigo de outro municipio.

    Args:
        painel: Cliente HTTP com base temporaria.
    """
    result = enviar_chat(
        painel,
        "Como esta o clima?",
        {"codigo_ibge": 1, "cultura": "Soja"},
        2,
        "Soja",
    )
    assert result.status_code == 200
    assert "Aguarde" in result.json["response"]["resposta"]["children"]


def test_seguro_local_sem_informacao_ou_envio_externo(painel, monkeypatch):
    """Calcula seguro localmente e nao envia seu historico ao provedor."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API", raising=False)
    ausencia = enviar_chat(painel, "Qual meu seguro?", None, 1, "Soja", modo="seguro")
    assert "Não há informação" in ausencia.json["response"]["resposta"]["children"]
    assert "historico-chat" not in ausencia.json["response"]
    cadastro = painel.post(
        "/_dash-update-component",
        json={
            "output": "..cadastro-status.children...cadastro-versao.data..",
            "outputs": [
                {"id": "cadastro-status", "property": "children"},
                {"id": "cadastro-versao", "property": "data"},
            ],
            "inputs": [{"id": "cadastrar", "property": "n_clicks", "value": 1}],
            "state": [
                {"id": "cadastro-uf", "property": "value", "value": "MG"},
                {"id": "cadastro-cidade", "property": "value", "value": 1},
                {"id": "cadastro-cultura", "property": "value", "value": "Soja"},
                {"id": "cadastro-versao", "property": "data", "value": 0},
            ],
            "changedPropIds": ["cadastrar.n_clicks"],
        },
    )
    assert cadastro.status_code == 200
    result = enviar_chat(
        painel, "Qual minha indenização?", None, 1, "Soja", modo="seguro"
    )
    historico = result.json["response"]["historico-chat"]["data"]
    resposta = historico["mensagens"][-1]["content"]
    assert all(
        termo in resposta for termo in ("Normal (0%)", "Alerta (10%)", "Crítico (20%)")
    )
    ausente = enviar_chat(
        painel, "E para outra cultura?", None, 1, "Cana", modo="seguro"
    )
    assert "Não há informação" in ausente.json["response"]["resposta"]["children"]
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setattr(
        "dashboard.app.responder",
        lambda *args: pytest.fail("Não enviar histórico local."),
    )
    troca = enviar_chat(
        painel,
        "Como está o clima?",
        {"codigo_ibge": 1, "cultura": "Soja"},
        1,
        "Soja",
        historico,
    )
    assert "encerrada" in troca.json["response"]["resposta"]["children"]


def test_conversa_preserva_historico_e_reinicia_por_selecao(
    painel_cadastrado, monkeypatch
):
    """Reenvia a conversa da mesma selecao e a limpa ao trocar de cidade."""
    painel = painel_cadastrado
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    chamadas = []

    def resposta(pergunta, contexto, historico):
        chamadas.append((pergunta, list(historico)))
        return "Resposta de teste."

    monkeypatch.setattr("dashboard.app.responder", resposta)
    contexto = {"codigo_ibge": 1, "cultura": "Soja"}
    primeiro = enviar_chat(painel, "Choveu?", contexto, 1, "Soja")
    assert primeiro.status_code == 200
    conversa = primeiro.json["response"]["historico-chat"]["data"]
    assert [mensagem["role"] for mensagem in conversa["mensagens"]] == [
        "user",
        "assistant",
    ]
    segundo = enviar_chat(painel, "E amanhã?", contexto, 1, "Soja", conversa)
    assert segundo.status_code == 200
    assert chamadas[1][1] == conversa["mensagens"]
    assert segundo.json["response"]["pergunta"]["value"] == ""
    atualizado = segundo.json["response"]["historico-chat"]["data"]
    assert len(atualizado["mensagens"]) == 4
    troca = enviar_chat(
        painel, "", contexto, 2, "Soja", atualizado, gatilho="filtro-cidade.value"
    )
    assert troca.json["response"]["historico-chat"]["data"] is None
    assert len(chamadas) == 2
    anterior = enviar_chat(
        painel,
        "E amanhã?",
        {"codigo_ibge": 2, "cultura": "Soja"},
        2,
        "Soja",
        atualizado,
    )
    assert "Não há informação" in anterior.json["response"]["resposta"]["children"]
    assert len(chamadas) == 2


def test_limpar_conversa_apaga_historico_e_reinicia_proxima_pergunta(
    painel_cadastrado, monkeypatch
):
    """Limpa a sessao sem chamar o agente e nao reenvia mensagens antigas."""
    painel = painel_cadastrado
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    chamadas = []

    def resposta(pergunta, contexto, historico):
        chamadas.append(list(historico))
        return "Resposta anterior."

    monkeypatch.setattr("dashboard.app.responder", resposta)
    contexto = {"codigo_ibge": 1, "cultura": "Soja"}
    conversa = enviar_chat(painel, "Choveu?", contexto, 1, "Soja").json["response"][
        "historico-chat"
    ]["data"]
    limpo = enviar_chat(
        painel,
        "Rascunho",
        contexto,
        1,
        "Soja",
        conversa,
        gatilho="limpar-chat.n_clicks",
    ).json["response"]
    assert limpo["historico-chat"]["data"] is None
    assert limpo["pergunta"]["value"] == ""
    assert limpo["resposta"]["children"] == ""
    assert "Resposta anterior." not in json.dumps(limpo["mensagens-chat"])
    assert len(chamadas) == 1
    enviar_chat(
        painel, "Nova pergunta", contexto, 1, "Soja", limpo["historico-chat"]["data"]
    )
    assert chamadas == [[], []]


def test_falha_no_chat_preserva_mensagem_e_historico(painel_cadastrado, monkeypatch):
    """Falha no agente nao apaga a pergunta nem adiciona resposta ficticia."""
    painel = painel_cadastrado
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    contexto = {"codigo_ibge": 1, "cultura": "Soja"}
    historico = {
        "codigo": 1,
        "cultura": "Soja",
        "mensagens": [
            {"role": "user", "content": "Primeira pergunta", "hora": "10:00"},
            {"role": "assistant", "content": "Resposta", "hora": "10:00"},
        ],
    }

    def falhar(*args):
        raise RuntimeError("erro simulado")

    monkeypatch.setattr("dashboard.app.responder", falhar)
    retorno = enviar_chat(painel, "Nova pergunta", contexto, 1, "Soja", historico)
    assert retorno.status_code == 200
    response = retorno.json["response"]
    assert "Não foi possível" in response["resposta"]["children"]
    assert "historico-chat" not in response
    assert "mensagens-chat" not in response
    assert "pergunta" not in response


def test_modelo_groq_indisponivel_orienta_configuracao(painel_cadastrado, monkeypatch):
    """Distingue modelo indisponivel sem apagar a pergunta."""
    painel = painel_cadastrado
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")

    def falhar(*args):
        request = httpx.Request(
            "POST", "https://api.groq.com/openai/v1/chat/completions"
        )
        raise NotFoundError(
            "modelo indisponivel",
            response=httpx.Response(404, request=request),
            body=None,
        )

    monkeypatch.setattr("dashboard.app.responder", falhar)
    result = enviar_chat(
        painel, "Olá", {"codigo_ibge": 1, "cultura": "Soja"}, 1, "Soja"
    )
    resposta = result.json["response"]
    assert "GROQ_MODEL" in resposta["resposta"]["children"]
    assert "pergunta" not in resposta


def test_chat_exibe_erro_de_configuracao_langsmith(painel_cadastrado, monkeypatch):
    """Orienta configurar a chave sem apagar a pergunta."""
    painel = painel_cadastrado
    monkeypatch.setenv("GROQ_API_KEY", "chave-de-teste")
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.delenv("LANGSMITH_API_KEY", raising=False)
    retorno = enviar_chat(
        painel, "Olá", {"codigo_ibge": 1, "cultura": "Soja"}, 1, "Soja"
    )
    resposta = retorno.json["response"]
    assert "LANGSMITH_API_KEY" in resposta["resposta"]["children"]
    assert "pergunta" not in resposta


@pytest.mark.parametrize("host", [None, "0.0.0.0"])
def test_endereco_padrao_e_configuravel(monkeypatch, host):
    """Mantem loopback como padrao e permite escutar na rede do container.

    Args:
        monkeypatch: Fixture para substituir a inicializacao do servidor.
        host: Endereco configurado, ou None para testar o padrao.
    """
    monkeypatch.delenv("DASH_HOST", raising=False)
    monkeypatch.delenv("DASH_PORT", raising=False)
    monkeypatch.setattr("dashboard.app.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setattr("dashboard.app.importar_municipios_carteira", lambda path: 0)
    monkeypatch.setattr("dashboard.app.garantir_municipio_padrao", lambda path: None)
    if host:
        monkeypatch.setenv("DASH_HOST", host)
    calls = {}

    class FakeApp:
        def run(self, **kwargs):
            calls.update(kwargs)

    monkeypatch.setattr("dashboard.app.criar_app", lambda path: FakeApp())
    main()
    assert calls == {"host": host or "127.0.0.1", "port": 8050, "debug": False}
