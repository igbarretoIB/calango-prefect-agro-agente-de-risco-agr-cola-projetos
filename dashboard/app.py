"""Interface Dash para clima, cadastro e indicadores agroclimaticos."""

import logging
import os
import secrets
import sqlite3
from datetime import date, datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

import folium
import httpx
import plotly.graph_objects as go
import requests
from branca.element import Element, MacroElement, Template
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update
from dash_iconify import DashIconify
from dotenv import load_dotenv
from groq import GroqError, NotFoundError
from itsdangerous import BadSignature, URLSafeSerializer
from playwright.sync_api import Error as PlaywrightError
from prefect.exceptions import PrefectException
from shapely.geometry import MultiPolygon, Polygon

from agente.chat import ConfiguracaoLangSmithError, responder
from agente.seguro import responder_seguro
from dashboard.fluxo_cadastro import executar_cadastro
from dashboard.fluxo_relatorio import executar_fluxo
from dashboard.servicos import consultar_clima, desvio, montar_contexto
from src.carteira import preparar_carteira, preparar_esquema, seguros
from src.dataset import ROOT, STATES
from src.indicadores import culturas, produtividade
from src.municipios import (
    DATABASE,
    MUNICIPIO_PADRAO,
    UF_PADRAO,
    Municipio,
    cadastrados,
    catalogo,
    centroide_geobr,
    garantir_municipio_padrao,
    importar_municipios_carteira,
    limite_geobr,
    preparar_cadastro,
)
from src.risco import avaliar_risco, classificar_precipitacao, classificar_temperatura

logger = logging.getLogger(__name__)

ICONE = "solar:"


def icone(nome: str, tamanho: int = 20) -> html.Span:
    """Cria um icone decorativo para a interface.

    Args:
        nome: Nome do icone da colecao Solar.
        tamanho: Largura em pixels.

    Returns:
        Componente de icone.
    """
    return html.Span(
        DashIconify(icon=f"{ICONE}{nome}", width=tamanho),
        className="ui-icon",
        **{"aria-hidden": "true"},
    )


def texto_numero(valor: float | None, unidade: str) -> str:
    """Formata um numero opcional com sua unidade.

    Args:
        valor: Numero a apresentar.
        unidade: Unidade associada.

    Returns:
        Valor formatado ou indicacao de indisponibilidade.
    """
    return f"{valor:.1f} {unidade}" if valor is not None else "Indisponível"


def selecao_cadastrada(
    database: Path, codigo: int | None, cultura: str | None, uf: str | None = None
) -> tuple[Municipio | None, dict | None]:
    """Busca o municipio e o seguro correspondentes a uma selecao valida.

    Args:
        database: Base de municipios e seguros.
        codigo: Codigo do municipio selecionado.
        cultura: Cultura selecionada.
        uf: UF selecionada, quando informada.

    Returns:
        Municipio e apolice, ou valores ausentes se nao houver cadastro.
    """
    if not codigo or not cultura:
        return None, None
    cidade = next(
        (item for item in cadastrados(database) if item.codigo_ibge == codigo), None
    )
    if cidade is None or (uf is not None and cidade.uf != uf):
        return None, None
    if cultura not in culturas(cidade.uf, database):
        return None, None
    apolice = next(
        (item for item in seguros(database, codigo) if item["cultura"] == cultura),
        None,
    )
    return cidade, apolice


def painel_risco(clima: dict, apolice: dict | None) -> html.Section:
    """Apresenta risco simulado atual e diario para a cultura selecionada.

    Args:
        clima: Dados climaticos atuais e previstos.
        apolice: Limites e valor simulados, ou None se nao houver cadastro.

    Returns:
        Secao de alertas climaticos.
    """
    titulo = html.H2([icone("danger-triangle-bold"), "Alertas de risco simulados"])
    if apolice is None:
        return html.Section(
            [
                titulo,
                html.P(
                    "Cadastre esta cultura no município para gerar limites simulados."
                ),
            ],
            className="panel notice",
        )
    minimo = apolice["precipitacao_minima_mm"]
    maximo = apolice["temperatura_maxima_c"]
    temperatura, chuva, nivel, fator = avaliar_risco(
        clima["temperature_current_c"], clima["rainfall_next_7d_mm"], maximo, minimo
    )
    icones = {
        "Normal": "check-circle-bold",
        "Alerta": "danger-triangle-bold",
        "Crítico": "danger-circle-bold",
    }
    dias = []
    for dia in clima["daily_forecast"]:
        maxima = dia.get("temperature_max_c")
        temp_dia = (
            classificar_temperatura(maxima, maximo)
            if maxima is not None
            else "Indisponível"
        )
        chuva_dia = classificar_precipitacao(dia["precipitation_mm"], minimo)
        dias.append(
            html.Tr(
                [
                    html.Td(dia["date"]),
                    html.Td(
                        [
                            icone(icones.get(temp_dia, "question-circle-bold"), 16),
                            f" {temp_dia} ({texto_numero(maxima, '°C')})",
                        ]
                    ),
                    html.Td(
                        [
                            icone(icones[chuva_dia], 16),
                            f" {chuva_dia} ({texto_numero(dia['precipitation_mm'], 'mm')})",
                        ]
                    ),
                ]
            )
        )
    return html.Section(
        [
            titulo,
            html.P(
                f"Limites simulados: temperatura máxima {maximo:.1f} °C; precipitação mínima {minimo:.1f} mm."
            ),
            html.P([icone(icones[temperatura]), f" Temperatura atual: {temperatura}."]),
            html.P(
                [icone(icones[chuva]), f" Chuva prevista acumulada em 7 dias: {chuva}."]
            ),
            html.P(
                [
                    icone(icones[nivel]),
                    f" Hoje: {nivel} — indenização simulada de {fator:.0%}: R$ {apolice['valor_segurado'] * fator:.2f}.",
                ]
            ),
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [
                                html.Th("Data"),
                                html.Th("Temperatura máxima prevista"),
                                html.Th("Chuva diária prevista"),
                            ]
                        )
                    ),
                    html.Tbody(dias),
                ]
            ),
            html.Small(
                "Valores e limites aleatórios para demonstração; não representam contrato ou pagamento. As chuvas são previsões, inclusive para hoje."
            ),
        ],
        className="panel notice",
    )


def condicao_climatica(codigo: int | None, noite: bool = False) -> tuple[str, str]:
    """Traduz codigos WMO do Open-Meteo para icone e descricao.

    Args:
        codigo: Codigo meteorologico WMO, quando disponivel.
        noite: Indica que a condicao atual corresponde ao periodo noturno.

    Returns:
        Icone e descricao textual da condicao.
    """
    if codigo == 0:
        return ("🌙", "Céu limpo") if noite else ("☀️", "Céu limpo")
    if codigo in (1, 2):
        return ("☁️", "Parcialmente nublado") if noite else ("🌤️", "Parcialmente nublado")
    if codigo == 3:
        return "☁️", "Nublado"
    if codigo in (45, 48):
        return "🌫️", "Neblina"
    if codigo in (51, 53, 55, 56, 57):
        return "🌦️", "Garoa"
    if codigo in (61, 63, 65, 66, 67, 80, 81, 82):
        return "🌧️", "Chuva"
    if codigo in (71, 73, 75, 77, 85, 86):
        return "❄️", "Neve"
    if codigo in (95, 96, 99):
        return "⛈️", "Trovoadas"
    return "—", "Condição indisponível"


def previsao_semana(clima: dict) -> html.Section:
    """Apresenta a condicao atual e previsoes diarias da cidade selecionada.

    Args:
        clima: Resposta da API, com a data de referencia e a serie prevista.

    Returns:
        Secao de clima atual e previsao de hoje e dos proximos seis dias.
    """
    dias = (
        "segunda-feira",
        "terça-feira",
        "quarta-feira",
        "quinta-feira",
        "sexta-feira",
        "sábado",
        "domingo",
    )
    cards = []
    for day in clima["daily_forecast"]:
        data = date.fromisoformat(day["date"])
        hoje = day["date"] == clima["reference_date"]
        codigo = clima.get("weather_code_current") if hoje else day.get("weather_code")
        simbolo, descricao = condicao_climatica(
            codigo, noite=hoje and clima.get("is_day") is False
        )
        informacoes = [
            html.Span(f"Mín. {texto_numero(day.get('temperature_min_c'), '°C')}"),
            html.Span(f"Máx. {texto_numero(day.get('temperature_max_c'), '°C')}"),
            html.Span(
                f"Chuva prevista: {texto_numero(day.get('precipitation_mm'), 'mm')}"
            ),
        ]
        if hoje:
            informacoes = [
                html.Strong(
                    f"Agora: {texto_numero(clima['temperature_current_c'], '°C')}"
                ),
                html.Span(
                    f"Umidade atual: {texto_numero(clima.get('humidity_current_percent'), '%')}"
                ),
                html.Span(
                    f"Vento atual: {texto_numero(clima.get('wind_speed_current_kmh'), 'km/h')}"
                ),
                *informacoes,
            ]
        cards.append(
            html.Article(
                [
                    html.Strong(f"{'Hoje · ' if hoje else ''}{dias[data.weekday()]}"),
                    html.Span(data.strftime("%d/%m/%Y")),
                    html.Span(
                        simbolo,
                        className="weather-icon",
                        role="img",
                        **{"aria-label": descricao},
                    ),
                    html.Span(descricao, className="weather-description"),
                    *informacoes,
                ],
                className="weather-card weather-today" if hoje else "weather-card",
            )
        )
    return html.Section(
        [
            html.H2(
                [
                    icone("cloud-sun-2-bold"),
                    "Clima hoje e previsão para os próximos dias",
                ]
            ),
            html.Div(cards, className="weather-days"),
            html.Small(
                "Fonte: Open-Meteo. Condições atuais modeladas; temperaturas mínima e "
                "máxima e chuva são previsões diárias. Fuso: America/Sao_Paulo."
            ),
        ],
        className="panel",
    )


def grafico_mapa(
    latitude: float,
    longitude: float,
    nome: str,
    descricao: str = "Ponto representativo municipal",
    zoom: int = 10,
    limite: Polygon | MultiPolygon | None = None,
) -> go.Figure:
    """Cria um mapa com o ponto representativo da cidade.

    Args:
        latitude: Latitude municipal.
        longitude: Longitude municipal.
        nome: Nome do municipio.
        descricao: Descricao do ponto apresentado no mapa.
        zoom: Nivel inicial de aproximacao.
        limite: Geometria municipal em WGS84, quando disponivel.

    Returns:
        Figura interativa de mapa.
    """
    figure = go.Figure(
        go.Scattermap(
            lat=[latitude],
            lon=[longitude],
            text=[nome],
            mode="markers",
            marker={"size": 15, "color": "#08752A"},
            hovertemplate=(
                "<b>%{text}</b><br>Latitude: %{lat:.4f}<br>"
                f"Longitude: %{{lon:.4f}}<br>{descricao}<extra></extra>"
            ),
        )
    )
    if limite is not None:
        latitudes: list[float | None] = []
        longitudes: list[float | None] = []
        poligonos = limite.geoms if isinstance(limite, MultiPolygon) else [limite]
        for poligono in poligonos:
            for anel in [poligono.exterior, *poligono.interiors]:
                for longitude_anel, latitude_anel, *_ in anel.coords:
                    longitudes.append(longitude_anel)
                    latitudes.append(latitude_anel)
                longitudes.append(None)
                latitudes.append(None)
        figure.add_trace(
            go.Scattermap(
                lat=latitudes,
                lon=longitudes,
                mode="lines",
                line={"color": "#e72f31", "width": 3},
                hoverinfo="skip",
                showlegend=False,
            )
        )
    figure.update_layout(
        map={
            "style": "open-street-map",
            "center": {"lat": latitude, "lon": longitude},
            "zoom": zoom,
        },
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        height=330,
        showlegend=False,
    )
    return figure


def mapa_nasa_html(
    latitude: float, longitude: float, nome: str, limite: Polygon | MultiPolygon
) -> str:
    """Cria um mapa Folium com o mosaico historico Blue Marble da NASA.

    Args:
        latitude: Latitude municipal.
        longitude: Longitude municipal.
        nome: Nome do municipio e UF.
        limite: Geometria municipal em WGS84.

    Returns:
        Documento HTML do mapa para exibicao no painel.
    """
    mapa = folium.Map(
        location=[latitude, longitude], zoom_start=12, tiles=None, control_scale=True
    )
    imagens = folium.TileLayer(
        tiles=(
            "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
            "BlueMarble_NextGeneration/default/"
            "GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg"
        ),
        attr=(
            "NASA Global Imagery Browse Services (GIBS), "
            "Earth Science Data and Information System (ESDIS)"
        ),
        name="NASA GIBS / Blue Marble",
        max_native_zoom=8,
        max_zoom=18,
    )
    imagens.add_to(mapa)
    folium.GeoJson(
        data=limite.__geo_interface__,
        style_function=lambda _: {"color": "#e72f31", "weight": 3, "fill": False},
    ).add_to(mapa)
    popup = (
        f"<strong>{escape(nome)}</strong><br>Centroide municipal<br>"
        f"Latitude: {latitude:.4f}<br>Longitude: {longitude:.4f}"
    )
    folium.Marker(
        [latitude, longitude],
        tooltip=escape(nome),
        popup=folium.Popup(popup, max_width=300),
        icon=folium.Icon(color="green", icon="info-sign"),
    ).add_to(mapa)
    mapa.get_root().html.add_child(
        Element(
            '<div id="falha-imagem" style="position:absolute;z-index:1000;top:10px;'
            "left:55px;right:10px;padding:8px;background:#fff1f0;color:#a32025;"
            'font:14px Arial,sans-serif;">Carregando mapa. Se não aparecer, '
            "verifique a conexão.</div>"
        )
    )
    aviso = MacroElement()
    aviso._template = Template(
        f"""
{{% macro script(this, kwargs) %}}
document.getElementById("falha-imagem").remove();
{imagens.get_name()}.on("tileerror", function() {{
  if (document.getElementById("falha-imagem")) return;
  const aviso = document.createElement("div");
  aviso.id = "falha-imagem";
  aviso.textContent = "Não foi possível carregar parte das imagens NASA. Verifique a conexão.";
  aviso.style.cssText = "position:absolute;z-index:1000;top:10px;left:55px;right:10px;" +
    "padding:8px;background:#fff1f0;color:#a32025;font:14px Arial,sans-serif;";
  document.body.appendChild(aviso);
}});
{{% endmacro %}}
"""
    )
    mapa.add_child(aviso)
    return mapa.get_root().render()


def grafico_clima(clima: dict) -> go.Figure:
    """Compara series diarias historicas e previstas.

    Args:
        clima: Resposta da API meteorologica.

    Returns:
        Grafico de chuva e temperatura diaria.
    """
    figure = go.Figure()
    for label, days, color in (
        ("Histórico", clima["daily_history"][-14:], "#247a54"),
        ("Previsão", clima["daily_forecast"], "#d48b28"),
    ):
        figure.add_bar(
            name=f"Chuva {label}",
            x=[day["date"] for day in days],
            y=[day["precipitation_mm"] for day in days],
            marker_color=color,
        )
        figure.add_scatter(
            name=f"Temperatura média {label}",
            x=[day["date"] for day in days],
            y=[day.get("temperature_mean_c") for day in days],
            mode="lines+markers",
            yaxis="y2",
        )
    figure.update_layout(
        title="Histórico recente e previsão diária",
        yaxis={"title": "Chuva (mm/dia)"},
        yaxis2={"title": "Temperatura (°C)", "overlaying": "y", "side": "right"},
        barmode="group",
        legend={"orientation": "h"},
        margin={"l": 45, "r": 45, "t": 55, "b": 70},
    )
    return figure


def grafico_vento(clima: dict) -> go.Figure:
    """Cria a serie diaria de vento maximo historico e previsto.

    Args:
        clima: Resposta da API meteorologica.

    Returns:
        Grafico de vento maximo em km/h.
    """
    figure = go.Figure()
    for label, days in (
        ("Histórico", clima["daily_history"][-14:]),
        ("Previsão", clima["daily_forecast"]),
    ):
        figure.add_scatter(
            name=label,
            x=[day["date"] for day in days],
            y=[day.get("wind_speed_max_kmh") for day in days],
            mode="lines+markers",
        )
    figure.update_layout(
        title="Vento máximo diário",
        yaxis_title="Vento (km/h)",
        legend={"orientation": "h"},
        margin={"l": 45, "r": 30, "t": 55, "b": 70},
    )
    return figure


def grafico_produtividade(registros: list[dict]) -> go.Figure:
    """Cria um grafico do rendimento estadual anual da cultura selecionada.

    Args:
        registros: Registros anuais de rendimento e unidade.

    Returns:
        Grafico de barras com os valores estaduais.
    """
    figure = go.Figure(
        go.Bar(
            x=[row["ano"] for row in registros],
            y=[row["rendimento"] for row in registros],
            marker_color="#39815c",
        )
    )
    unit = registros[0]["unidade"] if registros else ""
    figure.update_layout(
        title="Rendimento estadual por ano",
        xaxis={"title": "Ano", "type": "category"},
        yaxis_title=f"Rendimento ({unit})",
        margin={"l": 55, "r": 30, "t": 55, "b": 70},
    )
    return figure


def _grafico_vazio(titulo: str, mensagem: str) -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        title=titulo,
        xaxis={"visible": False},
        yaxis={"visible": False},
        annotations=[
            {
                "text": mensagem,
                "xref": "paper",
                "yref": "paper",
                "x": 0.5,
                "y": 0.5,
                "showarrow": False,
            }
        ],
        height=330,
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
    )
    return figure


def visualizacoes(
    cidade: Municipio | None, clima: dict | None, rendimentos: list[dict] | None
) -> html.Div:
    """Monta o mapa e os graficos, inclusive quando faltarem dados.

    Args:
        cidade: Municipio selecionado, se houver.
        clima: Dados meteorologicos disponiveis.
        rendimentos: Rendimentos estaduais da cultura selecionada.

    Returns:
        Grade de visualizacoes e respectivas fontes.
    """
    mensagem = "Selecione um município e uma cultura."
    sem_clima = "Dados climáticos indisponíveis." if cidade else mensagem
    sem_rendimento = "Rendimento estadual indisponível." if cidade else mensagem
    mapa = _grafico_vazio("Mapa do município", mensagem)
    chuva = (
        grafico_clima(clima)
        if clima is not None
        else _grafico_vazio("Temperatura e precipitação", sem_clima)
    )
    vento = (
        grafico_vento(clima)
        if clima is not None
        else _grafico_vazio("Vento máximo diário", sem_clima)
    )
    rendimento = (
        grafico_produtividade(rendimentos)
        if rendimentos
        else _grafico_vazio("Rendimento estadual por ano", sem_rendimento)
    )
    return html.Div(
        [
            html.Section(
                [
                    html.Div(
                        [
                            html.H2([icone("map-point-bold"), "Mapa do município"]),
                            dcc.RadioItems(
                                id="mapa-tipo",
                                options=[
                                    {"label": "Satélite NASA", "value": "nasa"},
                                    {"label": "Mapa", "value": "osm"},
                                ],
                                value="nasa",
                                inline=True,
                                persistence="nasa-blue-marble",
                                persistence_type="memory",
                                className="map-switch",
                            ),
                        ],
                        className="section-heading map-heading",
                    ),
                    html.Button(
                        [icone("map-point-bold", 16), "Centralizar no município"],
                        id="centralizar-mapa",
                        n_clicks=0,
                        className="map-center",
                    ),
                    dcc.Graph(id="grafico-mapa", figure=mapa),
                    html.Div(id="mapa-alternativo"),
                    html.Div(id="mapa-status", className="map-status", role="status"),
                    html.Small(
                        "Centroide municipal; mapa OpenStreetMap.",
                        id="mapa-fonte",
                    ),
                ],
                className="panel map-panel",
            ),
            html.Section(
                [dcc.Graph(id="grafico-clima", figure=chuva)], className="panel"
            ),
            html.Section(
                [dcc.Graph(id="grafico-vento", figure=vento)], className="panel"
            ),
            html.Section(
                [
                    dcc.Graph(id="grafico-produtividade", figure=rendimento),
                    html.Small("Referência estadual IBGE; não é previsão municipal."),
                ],
                className="panel",
            ),
        ],
        className="charts",
    )


def renderizar_conversa(mensagens: list[dict[str, str]]) -> list:
    """Renderiza as mensagens da sessao em baloes de conversa.

    Args:
        mensagens: Mensagens de usuario e agente com horario.

    Returns:
        Componentes visuais da conversa.
    """
    abertura = html.Div(
        [
            html.Div(
                [
                    "Olá! Sou o assistente Calango Agro. Posso ajudar você a "
                    "entender o clima e as referências de produtividade selecionadas."
                ],
                className="chat-bubble",
            ),
            html.Small("Calango AI"),
        ],
        className="chat-message assistant",
    )
    return [
        abertura,
        *[
            html.Div(
                [
                    html.Div(
                        dcc.Markdown(item["content"], link_target="_blank"),
                        className="chat-bubble",
                    ),
                    html.Small(
                        f"{'Você' if item['role'] == 'user' else 'Calango AI'}"
                        f" · {item['hora']}"
                    ),
                ],
                className=f"chat-message {'user' if item['role'] == 'user' else 'assistant'}",
            )
            for item in mensagens
        ],
    ]


def criar_app(database: Path = DATABASE, api_url: str | None = None) -> Dash:
    """Monta o painel usando uma base e uma API climaticas existentes.

    Args:
        database: Caminho da base SQLite.
        api_url: URL da API; se ausente, usa OPENMETEO_API_URL ou localhost.

    Returns:
        Aplicacao Dash pronta para executar.
    """
    preparar_cadastro(database)
    preparar_esquema(database)
    weather_url = api_url or os.environ.get(
        "OPENMETEO_API_URL", "http://127.0.0.1:8000"
    )
    app = Dash(__name__, title="Calango Agro", suppress_callback_exceptions=True)
    assinador = URLSafeSerializer(secrets.token_hex(32), salt="relatorio-painel")
    ufs = sorted(STATES.values())
    app.layout = html.Main(
        [
            html.Header(
                [
                    html.Img(
                        src=app.get_asset_url("logo_calango_agro.png"),
                        alt="Calango Agro Seguros Agrícolas",
                        className="brand-logo",
                    ),
                    html.Div(
                        [
                            html.Span(
                                "INTELIGÊNCIA AGROCLIMÁTICA", className="eyebrow"
                            ),
                            html.H1("Clima e produtividade"),
                            html.P(
                                "Dados que ajudam você a enxergar o campo com mais clareza."
                            ),
                        ],
                        className="brand-copy",
                    ),
                    html.Div(
                        [icone("pulse-2-bold"), " Monitoramento agroclimático"],
                        className="header-badge",
                    ),
                ],
                className="site-header",
            ),
            html.Details(
                [
                    html.Summary(
                        [
                            icone("map-point-add-bold"),
                            "Cadastrar ou atualizar município",
                        ]
                    ),
                    html.P(
                        "A coordenada é um ponto representativo da malha municipal geobr 2020."
                    ),
                    html.Div(
                        [
                            dcc.Dropdown(
                                ufs, placeholder="Selecione a UF", id="cadastro-uf"
                            ),
                            dcc.Dropdown(
                                placeholder="Selecione o município",
                                id="cadastro-cidade",
                            ),
                            dcc.Dropdown(
                                placeholder="Selecione a cultura IBGE",
                                id="cadastro-cultura",
                            ),
                            html.Button(
                                [icone("add-circle-bold"), "Cadastrar / atualizar"],
                                id="cadastrar",
                                n_clicks=0,
                            ),
                        ],
                        className="filters",
                    ),
                    html.Div(id="cadastro-status", role="status"),
                ],
                className="panel cadastro-panel",
            ),
            dcc.Store(id="cadastro-versao", data=0),
            html.Section(
                [
                    html.Div(
                        [
                            html.Div(
                                [
                                    html.Span("ÁREA DE ANÁLISE", className="eyebrow"),
                                    html.H2(
                                        [icone("tuning-2-bold"), "Selecionar análise"]
                                    ),
                                ]
                            ),
                            html.Span("Dados por município", className="section-tag"),
                        ],
                        className="section-heading",
                    ),
                    html.Div(
                        [
                            dcc.Dropdown(placeholder="UF cadastrada", id="filtro-uf"),
                            dcc.Dropdown(
                                placeholder="Município cadastrado", id="filtro-cidade"
                            ),
                            dcc.Dropdown(placeholder="Cultura", id="filtro-cultura"),
                            html.Button(
                                [icone("refresh-bold"), "Atualizar clima"],
                                id="atualizar",
                                n_clicks=0,
                            ),
                        ],
                        className="filters",
                    ),
                ],
                className="panel",
            ),
            dcc.Loading(html.Div(id="dados", role="status")),
            dcc.Store(id="contexto"),
            dcc.Store(id="contexto-relatorio"),
            dcc.Store(id="historico-chat", storage_type="memory"),
            dcc.Store(id="relatorio-em-andamento", data=False),
            dcc.Store(id="chat-em-andamento", data=False),
            html.Section(
                [
                    html.H2([icone("document-text-bold"), "Relatório técnico"]),
                    html.P(
                        "Ao gerar, os dados públicos selecionados serão enviados à Groq; "
                        "o mapa consulta o OpenStreetMap e a execução é registrada no Prefect. "
                        "Se o LangSmith estiver ativado, a análise e os dados enviados "
                        "ao agente também serão registrados nesse serviço; a geração "
                        "do PDF registra apenas dados operacionais, sem seu conteúdo. "
                        "A análise gerada por IA exige revisão profissional."
                    ),
                    html.Button(
                        [icone("file-download-bold"), "Gerar relatório PDF"],
                        id="gerar-relatorio",
                        n_clicks=0,
                        disabled=True,
                    ),
                    html.P(
                        "Selecione uma cidade e cultura cadastradas.",
                        id="relatorio-disponibilidade",
                        role="status",
                    ),
                    dcc.Download(id="download-relatorio"),
                    dcc.Loading(html.Div(id="relatorio-status", role="status")),
                ],
                className="panel report-panel",
            ),
            html.Section(
                [
                    html.Div(
                        [
                            html.Div(
                                icone("chat-round-dots-bold", 25),
                                className="chat-avatar",
                            ),
                            html.Div(
                                [
                                    html.H2("Calango AI"),
                                    html.Span(
                                        "Assistente agroclimático",
                                        className="chat-subtitle",
                                    ),
                                ]
                            ),
                            html.Span(
                                [html.Span(className="status-dot"), " IA sob demanda"],
                                className="chat-badge",
                            ),
                            html.Button(
                                [icone("trash-bin-trash-bold", 18), "Limpar conversa"],
                                id="limpar-chat",
                                n_clicks=0,
                                className="chat-clear",
                                title="Limpar mensagens e histórico desta aba",
                                disabled=True,
                            ),
                        ],
                        className="chat-header",
                    ),
                    html.P(
                        "No modo clima, a conversa recente e os dados selecionados serão enviados "
                        "à Groq. Não inclua dados pessoais, apólices ou credenciais. "
                        "Se o LangSmith estiver ativado, perguntas, histórico, dados e "
                        "respostas também serão registrados nesse serviço. "
                        "No modo seguro simulado, as respostas são calculadas localmente; "
                        "se ativado, esse serviço também registra a pergunta, o histórico "
                        "e a resposta, incluindo os valores simulados. "
                        "A sessão é reiniciada ao trocar de modo, cidade ou cultura.",
                        className="chat-privacy",
                    ),
                    dcc.RadioItems(
                        id="chat-modo",
                        options=[
                            {
                                "label": "Clima e produtividade (Groq)",
                                "value": "clima",
                                "disabled": True,
                            },
                            {
                                "label": "Seguro simulado (local)",
                                "value": "seguro",
                                "disabled": True,
                            },
                        ],
                        value="clima",
                    ),
                    html.P(
                        "Selecione uma cidade e cultura cadastradas.",
                        id="chat-disponibilidade",
                        className="chat-privacy",
                        role="status",
                    ),
                    html.Div(
                        renderizar_conversa([]),
                        id="mensagens-chat",
                        className="chat-messages",
                        role="log",
                        **{"aria-live": "polite"},
                    ),
                    html.Div(
                        [
                            dcc.Textarea(
                                id="pergunta",
                                placeholder="Escreva sua mensagem...",
                                maxLength=4000,
                                disabled=True,
                            ),
                            html.Button(
                                [icone("plain-2-bold", 21), html.Span("Enviar")],
                                id="perguntar",
                                n_clicks=0,
                                disabled=True,
                            ),
                        ],
                        className="chat-composer",
                    ),
                    dcc.Loading(
                        html.Div(id="resposta", role="status", className="chat-status")
                    ),
                ],
                className="panel chat-panel",
            ),
        ]
    )

    @app.callback(Output("cadastro-cidade", "options"), Input("cadastro-uf", "value"))
    def opcoes_catalogo(uf):
        if not uf:
            return []
        return [
            {"label": nome, "value": codigo} for codigo, nome in catalogo(uf, database)
        ]

    @app.callback(Output("cadastro-cultura", "options"), Input("cadastro-uf", "value"))
    def opcoes_cultura_cadastro(uf):
        return culturas(uf, database) if uf else []

    @app.callback(
        Output("cadastro-status", "children"),
        Output("cadastro-versao", "data"),
        Input("cadastrar", "n_clicks"),
        State("cadastro-uf", "value"),
        State("cadastro-cidade", "value"),
        State("cadastro-cultura", "value"),
        State("cadastro-versao", "data"),
        prevent_initial_call=True,
    )
    def registrar(_clicks, uf, codigo, cultura, versao):
        if not uf or not codigo or not cultura:
            return "Selecione UF, município e cultura.", no_update
        if codigo not in {item[0] for item in catalogo(uf, database)}:
            return "O município selecionado não pertence a esta UF.", no_update
        try:
            executar_cadastro(codigo, uf, cultura, database)
        except (
            OSError,
            RuntimeError,
            ValueError,
            KeyError,
            requests.RequestException,
            PrefectException,
            sqlite3.Error,
        ) as exc:
            logger.exception("Falha ao cadastrar municipio %s", codigo)
            return f"Não foi possível cadastrar o município: {exc}", no_update
        return "Município cadastrado ou atualizado com sucesso.", versao + 1

    @app.callback(
        Output("filtro-uf", "options"),
        Output("filtro-uf", "value"),
        Input("cadastro-versao", "data"),
        State("filtro-uf", "value"),
    )
    def opcoes_uf(_versao, selecionada):
        disponiveis = sorted({cidade.uf for cidade in cadastrados(database)})
        return disponiveis, selecionada if selecionada in disponiveis else (
            UF_PADRAO
            if UF_PADRAO in disponiveis
            else (disponiveis[0] if disponiveis else None)
        )

    @app.callback(
        Output("filtro-cidade", "options"),
        Output("filtro-cidade", "value"),
        Input("filtro-uf", "value"),
        Input("cadastro-versao", "data"),
        State("filtro-cidade", "value"),
    )
    def opcoes_cidades(uf, _versao, selecionada):
        disponiveis = [cidade for cidade in cadastrados(database) if cidade.uf == uf]
        options = [
            {"label": cidade.nome, "value": cidade.codigo_ibge}
            for cidade in disponiveis
        ]
        codes = [cidade.codigo_ibge for cidade in disponiveis]
        return options, selecionada if selecionada in codes else (
            MUNICIPIO_PADRAO
            if MUNICIPIO_PADRAO in codes
            else (codes[0] if codes else None)
        )

    @app.callback(
        Output("filtro-cultura", "options"),
        Output("filtro-cultura", "value"),
        Input("filtro-uf", "value"),
        State("filtro-cultura", "value"),
    )
    def opcoes_culturas(uf, selecionada):
        disponiveis = culturas(uf, database) if uf else []
        return disponiveis, selecionada if selecionada in disponiveis else (
            disponiveis[0] if disponiveis else None
        )

    @app.callback(
        Output("gerar-relatorio", "disabled"),
        Output("pergunta", "disabled"),
        Output("perguntar", "disabled"),
        Output("limpar-chat", "disabled"),
        Output("chat-modo", "options"),
        Output("relatorio-disponibilidade", "children"),
        Output("chat-disponibilidade", "children"),
        Input("filtro-uf", "value"),
        Input("filtro-cidade", "value"),
        Input("filtro-cultura", "value"),
        Input("cadastro-versao", "data"),
        Input("contexto", "data"),
        Input("contexto-relatorio", "data"),
        Input("relatorio-em-andamento", "data"),
        Input("chat-em-andamento", "data"),
    )
    def disponibilidade(
        uf, codigo, cultura, _versao, contexto, token, pdf_ocupado, chat_ocupado
    ):
        try:
            cidade, apolice = (
                selecao_cadastrada(database, codigo, cultura, uf)
                if uf
                else (None, None)
            )
        except sqlite3.Error:
            logger.exception("Falha ao verificar cadastro da selecao")
            cidade, apolice = None, None
            aviso = "Não foi possível verificar o cadastro. Consulte os logs."
        else:
            aviso = (
                "Não há informação de seguro para a cidade e cultura selecionadas. Cadastre a combinação."
                if uf and codigo and cultura
                else "Selecione uma cidade e cultura cadastradas."
            )
        cadastrado = cidade is not None and apolice is not None
        contexto_atual = (
            isinstance(contexto, dict)
            and contexto.get("codigo_ibge") == codigo
            and contexto.get("cultura") == cultura
            and contexto.get("uf") == uf
            and bool(token)
        )
        chat_bloqueado = not cadastrado or bool(chat_ocupado)
        opcoes = [
            {
                "label": "Clima e produtividade (Groq)",
                "value": "clima",
                "disabled": chat_bloqueado,
            },
            {
                "label": "Seguro simulado (local)",
                "value": "seguro",
                "disabled": chat_bloqueado,
            },
        ]
        return (
            not cadastrado or not contexto_atual or bool(pdf_ocupado),
            chat_bloqueado,
            chat_bloqueado,
            chat_bloqueado,
            opcoes,
            aviso
            if not cadastrado
            else ("" if contexto_atual else "Aguarde os dados climáticos da seleção."),
            aviso if not cadastrado else "",
        )

    @app.callback(
        Output("dados", "children"),
        Output("contexto", "data"),
        Output("contexto-relatorio", "data"),
        Input("filtro-cidade", "value"),
        Input("filtro-cultura", "value"),
        Input("atualizar", "n_clicks"),
        Input("cadastro-versao", "data"),
    )
    def atualizar(codigo, cultura, _clicks, _versao):
        if not codigo or not cultura:
            return (
                html.Div(
                    [
                        html.Div(
                            "Cadastre um município e selecione uma cultura para iniciar.",
                            className="panel",
                        ),
                        visualizacoes(None, None, None),
                    ]
                ),
                None,
                None,
            )
        cidade = next(
            (item for item in cadastrados(database) if item.codigo_ibge == codigo), None
        )
        if cidade is None or cultura not in culturas(cidade.uf, database):
            return (
                html.Div(
                    [
                        html.Div(
                            "Seleção inválida. Atualize os filtros.", className="panel"
                        ),
                        visualizacoes(None, None, None),
                    ]
                ),
                None,
                None,
            )
        rendimentos = produtividade(cidade.uf, cultura, database)
        try:
            clima = consultar_clima(cidade, weather_url)
            contexto = montar_contexto(cidade, cultura, clima, database)
            last = contexto["dia_comparado"]
            ref = contexto["referencia_estadual"]
            average = contexto["produtividade_media_estadual"]
            unit = contexto["produtividade_unidade"] or ""
            cards = [
                (
                    "Temperatura atual",
                    texto_numero(clima["temperature_current_c"], "°C"),
                ),
                (
                    "Vento atual",
                    texto_numero(clima.get("wind_speed_current_kmh"), "km/h"),
                ),
                (
                    "Chuva prevista 7 dias",
                    texto_numero(clima["rainfall_next_7d_mm"], "mm"),
                ),
                ("Rendimento estadual histórico", texto_numero(average, unit)),
            ]
            conteudo = html.Div(
                [
                    previsao_semana(clima),
                    html.Section(
                        [
                            html.Div(
                                [
                                    html.Div(
                                        [
                                            html.Span(
                                                "VISÃO DO MUNICÍPIO",
                                                className="eyebrow",
                                            ),
                                            html.H2(
                                                [
                                                    icone("map-point-bold"),
                                                    f"{cidade.nome} / {cidade.uf} — {cultura}",
                                                ]
                                            ),
                                        ]
                                    ),
                                    html.Span(
                                        [
                                            icone("check-circle-bold", 16),
                                            "Dados carregados",
                                        ],
                                        className="section-tag",
                                    ),
                                ],
                                className="section-heading",
                            ),
                            html.Div(
                                [
                                    html.Div(
                                        [html.Span(label), html.Strong(value)],
                                        className="card",
                                    )
                                    for label, value in cards
                                ],
                                className="cards",
                            ),
                            html.P(
                                f"Média estadual de rendimento: {contexto['produtividade_anos_validos']} "
                                "ano(s) com valor positivo entre 2023 e 2025; não é previsão municipal."
                            ),
                        ],
                        className="panel",
                    ),
                    html.Section(
                        [
                            html.H2(
                                [
                                    icone("danger-triangle-bold"),
                                    f"Indicadores de desvio — {last['date']}",
                                ]
                            ),
                            html.P(
                                "Temperatura diária: "
                                + desvio(
                                    last.get("temperature_mean_c"),
                                    ref["temperatura_c"],
                                    "°C",
                                )
                            ),
                            html.P(
                                "Precipitação diária: "
                                + desvio(
                                    last["precipitation_mm"],
                                    ref["precipitacao_diaria_mm"],
                                    "mm/dia",
                                )
                            ),
                            html.P(
                                "Referência: média mensal histórica dos municípios da UF, 1975–2024. "
                                "A chuva mensal foi dividida pelos dias do mês; não é uma normal diária observada. "
                                "Desvios não constituem diagnóstico agronômico ou decisão de seguro."
                            ),
                        ],
                        className="panel notice",
                    ),
                    painel_risco(
                        clima,
                        next(
                            (
                                item
                                for item in seguros(database, codigo)
                                if item["cultura"] == cultura
                            ),
                            None,
                        ),
                    ),
                    visualizacoes(cidade, clima, rendimentos),
                    html.Section(
                        [
                            html.H2(
                                [
                                    icone("calendar-date-bold"),
                                    "Previsão dos próximos dias",
                                ]
                            ),
                            html.Table(
                                [
                                    html.Thead(
                                        html.Tr(
                                            [
                                                html.Th(x)
                                                for x in (
                                                    "Data",
                                                    "Chuva",
                                                    "Temperatura média",
                                                    "Vento máximo",
                                                )
                                            ]
                                        )
                                    ),
                                    html.Tbody(
                                        [
                                            html.Tr(
                                                [
                                                    html.Td(day["date"]),
                                                    html.Td(
                                                        texto_numero(
                                                            day["precipitation_mm"],
                                                            "mm",
                                                        )
                                                    ),
                                                    html.Td(
                                                        texto_numero(
                                                            day.get(
                                                                "temperature_mean_c"
                                                            ),
                                                            "°C",
                                                        )
                                                    ),
                                                    html.Td(
                                                        texto_numero(
                                                            day.get(
                                                                "wind_speed_max_kmh"
                                                            ),
                                                            "km/h",
                                                        )
                                                    ),
                                                ]
                                            )
                                            for day in clima["daily_forecast"]
                                        ]
                                    ),
                                ]
                            ),
                            html.Small(
                                "Fonte: Open-Meteo; valores climáticos modelados. Referência temporal: America/Sao_Paulo."
                            ),
                        ],
                        className="panel",
                    ),
                    html.Section(
                        [
                            html.H2(
                                [icone("chart-2-bold"), "Rendimento estadual por ano"]
                            ),
                            html.Table(
                                [
                                    html.Thead(
                                        html.Tr(
                                            [
                                                html.Th("Ano"),
                                                html.Th("Rendimento estadual"),
                                            ]
                                        )
                                    ),
                                    html.Tbody(
                                        [
                                            html.Tr(
                                                [
                                                    html.Td(row["ano"]),
                                                    html.Td(
                                                        texto_numero(
                                                            row["rendimento"],
                                                            row["unidade"],
                                                        )
                                                    ),
                                                ]
                                            )
                                            for row in contexto["produtividade_anual"]
                                        ]
                                    ),
                                ]
                            ),
                            html.Small(
                                "Fonte: IBGE - Produção Agrícola Municipal. Conforme as notas "
                                "da fonte, os dados do último ano divulgado são preliminares."
                            ),
                        ],
                        className="panel",
                    ),
                ]
            )
            snapshot = {
                "contexto": contexto,
                "latitude": cidade.latitude,
                "longitude": cidade.longitude,
                "capturado_em": datetime.now(ZoneInfo("America/Sao_Paulo")).strftime(
                    "%d/%m/%Y %H:%M:%S"
                ),
                "condicao_atual": condicao_climatica(
                    clima.get("weather_code_current"),
                    clima.get("is_day") is False,
                )[1],
                "condicoes_previstas": [
                    condicao_climatica(day.get("weather_code"))[1]
                    for day in clima["daily_forecast"]
                ],
            }
            return conteudo, contexto, assinador.dumps(snapshot)
        except (
            requests.RequestException,
            ValueError,
            KeyError,
            TypeError,
            sqlite3.Error,
        ) as exc:
            logger.exception("Falha na consulta climatica ou nos dados de %s", codigo)
            if isinstance(exc, requests.RequestException):
                message = "API climática indisponível. Inicie o serviço e verifique a conexão."
            else:
                message = "Dados climáticos incompletos ou inválidos. Consulte os logs."
            return (
                html.Div(
                    [
                        html.Div(
                            [icone("danger-triangle-bold"), message],
                            className="panel error",
                            role="alert",
                        ),
                        visualizacoes(cidade, None, rendimentos),
                    ]
                ),
                None,
                None,
            )

    @app.callback(
        Output("grafico-mapa", "style"),
        Output("grafico-mapa", "figure"),
        Output("mapa-alternativo", "children"),
        Output("mapa-status", "children"),
        Output("mapa-fonte", "children"),
        Input("mapa-tipo", "value"),
        Input("filtro-cidade", "value"),
        Input("centralizar-mapa", "n_clicks"),
    )
    def selecionar_mapa(tipo, codigo, cliques):
        fonte = (
            "Centroide e limite municipal geobr 2020; mapa OpenStreetMap. "
            "Reduza o zoom para ver todo o limite."
        )
        cidade = next(
            (item for item in cadastrados(database) if item.codigo_ibge == codigo), None
        )
        if not cidade or tipo not in ("osm", "nasa"):
            return (
                {},
                _grafico_vazio("Mapa do município", "Selecione um município."),
                None,
                html.Span(
                    [
                        icone("danger-triangle-bold", 16),
                        "Mapa indisponível para a seleção atual.",
                    ],
                    className="status-warning",
                ),
                fonte,
            )
        try:
            latitude, longitude = centroide_geobr(cidade.codigo_ibge, cidade.uf)
            limite = limite_geobr(cidade.codigo_ibge, cidade.uf)
        except (OSError, RuntimeError, ValueError, KeyError, requests.RequestException):
            logger.exception("Falha ao obter malha do municipio %s", codigo)
            return (
                {},
                _grafico_vazio("Mapa do município", "Centroide indisponível."),
                None,
                html.Span(
                    [
                        icone("danger-triangle-bold", 16),
                        "Não foi possível obter a malha municipal para exibir centroide e limites.",
                    ],
                    className="status-warning",
                ),
                fonte,
            )
        if tipo == "osm":
            mapa = grafico_mapa(
                latitude, longitude, cidade.nome, "Centroide municipal", 12, limite
            )
            mapa.update_layout(uirevision=f"{codigo}:{cliques or 0}")
            return {}, mapa, None, "", fonte
        if tipo == "nasa":
            documento = mapa_nasa_html(
                latitude, longitude, f"{cidade.nome} / {cidade.uf}", limite
            )
            return (
                {"display": "none"},
                _grafico_vazio("Mapa do município", ""),
                html.Iframe(
                    srcDoc=documento,
                    title=f"Mapa de satélite de {cidade.nome}",
                    className="satellite-map",
                ),
                "Mosaico histórico Blue Marble de 2004, resolução de 500 m; "
                "não representa a situação atual nem detalhes urbanos. O PDF usa OpenStreetMap.",
                "Centroide e limite municipal geobr 2020. Reduza o zoom para ver "
                "todo o limite. NASA GIBS / ESDIS; "
                "a localização é enviada à NASA para exibir as imagens.",
            )

    @app.callback(
        Output("download-relatorio", "data"),
        Output("relatorio-status", "children"),
        Input("gerar-relatorio", "n_clicks"),
        State("contexto-relatorio", "data"),
        State("filtro-cidade", "value"),
        State("filtro-cultura", "value"),
        State("filtro-uf", "value"),
        prevent_initial_call=True,
        running=[(Output("relatorio-em-andamento", "data"), True, False)],
    )
    def baixar_relatorio(_clicks, token, codigo, cultura, uf):
        if not token:
            return (
                no_update,
                "Carregue os dados do município e da cultura antes de gerar.",
            )
        try:
            snapshot = assinador.loads(token)
        except BadSignature:
            return (
                no_update,
                "Os dados do relatório expiraram ou são inválidos. Atualize o clima.",
            )
        contexto = snapshot["contexto"]
        if (
            contexto["codigo_ibge"] != codigo
            or contexto["cultura"] != cultura
            or contexto["uf"] != uf
        ):
            return no_update, "Aguarde a atualização da cidade e cultura selecionadas."
        try:
            cidade, apolice = selecao_cadastrada(database, codigo, cultura, uf)
        except sqlite3.Error:
            logger.exception("Falha ao verificar cadastro do relatório")
            return no_update, "Não foi possível verificar o cadastro. Consulte os logs."
        if cidade is None or apolice is None:
            return (
                no_update,
                "Não há informação de seguro para a cidade e cultura selecionadas.",
            )
        if not (os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_API")):
            return no_update, "Configure GROQ_API_KEY ou GROQ_API para usar o agente."
        if not os.environ.get("PREFECT_API_URL"):
            return no_update, "Configure PREFECT_API_URL para gerar o relatório."
        clima = contexto["clima"]
        try:
            snapshot["apolice"] = apolice
            figuras = [
                grafico_mapa(
                    snapshot["latitude"], snapshot["longitude"], contexto["municipio"]
                ),
                grafico_clima(clima),
                grafico_vento(clima),
                grafico_produtividade(contexto["produtividade_anual"]),
            ]
            pdf = executar_fluxo(snapshot, figuras)
        except ConfiguracaoLangSmithError as exc:
            return no_update, str(exc)
        except GroqError as exc:
            logger.error("Falha na Groq ao gerar relatório: %s", type(exc).__name__)
            return (
                no_update,
                "A Groq não gerou a análise. Verifique a chave e o modelo.",
            )
        except httpx.HTTPError as exc:
            logger.error("Falha HTTP ao gerar relatório: %s", type(exc).__name__)
            return no_update, "Falha ao conectar ao Prefect. Verifique o servidor."
        except PrefectException as exc:
            logger.error("Falha no Prefect ao gerar relatório: %s", type(exc).__name__)
            return no_update, "O fluxo Prefect falhou. Consulte a execução no Prefect."
        except PlaywrightError as exc:
            logger.error("Falha no navegador do relatório: %s", type(exc).__name__)
            return no_update, "O navegador não conseguiu gerar o PDF. Consulte os logs."
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
            logger.error("Falha ao gerar relatório: %s", type(exc).__name__)
            return no_update, (
                "Não foi possível gerar o relatório. Verifique a execução no Prefect "
                "e os logs do painel, incluindo a conexão com o mapa."
            )
        return dcc.send_bytes(pdf, "relatorio-calango-agro.pdf"), (
            "Relatório gerado. Revise a análise antes de utilizá-la."
        )

    @app.callback(
        Output("historico-chat", "data"),
        Output("mensagens-chat", "children"),
        Output("resposta", "children"),
        Output("pergunta", "value"),
        Input("perguntar", "n_clicks"),
        Input("limpar-chat", "n_clicks"),
        Input("filtro-cidade", "value"),
        Input("filtro-cultura", "value"),
        Input("chat-modo", "value"),
        State("pergunta", "value"),
        State("contexto", "data"),
        State("historico-chat", "data"),
        State("filtro-uf", "value"),
        prevent_initial_call=True,
        running=[
            (Output("chat-em-andamento", "data"), True, False),
        ],
    )
    def perguntar(
        _clicks,
        _limpar,
        codigo,
        cultura,
        modo,
        pergunta,
        contexto,
        historico,
        uf,
    ):
        if any(
            prop in ctx.triggered_prop_ids
            for prop in (
                "limpar-chat.n_clicks",
                "filtro-cidade.value",
                "filtro-cultura.value",
                "chat-modo.value",
            )
        ):
            return None, renderizar_conversa([]), "", ""
        if modo not in ("clima", "seguro"):
            return no_update, no_update, "Selecione o modo de conversa.", no_update
        if modo == "clima" and not contexto:
            return (
                no_update,
                no_update,
                "Carregue os dados de um município e cultura antes de perguntar.",
                no_update,
            )
        if modo == "clima" and (
            contexto["codigo_ibge"] != codigo or contexto["cultura"] != cultura
        ):
            return (
                no_update,
                no_update,
                "Aguarde a atualização dos dados da cidade e cultura selecionadas.",
                no_update,
            )
        try:
            cidade, apolice = (
                selecao_cadastrada(database, codigo, cultura, uf)
                if uf
                else (None, None)
            )
        except sqlite3.Error:
            logger.exception("Falha ao verificar cadastro do chat")
            return (
                no_update,
                no_update,
                "Não foi possível verificar o cadastro. Consulte os logs.",
                no_update,
            )
        if cidade is None or apolice is None:
            return (
                no_update,
                no_update,
                "Não há informação de seguro para a cidade e cultura selecionadas.",
                no_update,
            )
        if not pergunta or not pergunta.strip():
            return no_update, no_update, "Digite uma pergunta.", no_update
        if modo == "clima" and not (
            os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_API")
        ):
            return (
                no_update,
                no_update,
                "Configure GROQ_API_KEY ou GROQ_API no ambiente para usar o agente.",
                no_update,
            )
        if historico is None:
            mensagens = []
        elif (
            isinstance(historico, dict)
            and historico.get("codigo") == codigo
            and historico.get("cultura") == cultura
            and historico.get("modo", "clima") == modo
            and isinstance(historico.get("mensagens"), list)
        ):
            mensagens = historico["mensagens"]
        else:
            return (
                None,
                renderizar_conversa([]),
                "A conversa anterior foi encerrada. Envie a pergunta novamente.",
                no_update,
            )
        if len(mensagens) > 20 or any(
            not isinstance(item, dict)
            or not isinstance(item.get("hora"), str)
            or len(item["hora"]) > 5
            for item in mensagens
        ):
            return (
                None,
                renderizar_conversa([]),
                "Histórico inválido. Envie a pergunta novamente.",
                no_update,
            )
        try:
            anteriores = mensagens[-18:]
            if modo == "seguro":
                clima = consultar_clima(cidade, weather_url)
                resposta = responder_seguro(
                    f"{cidade.nome}/{cidade.uf}",
                    cultura,
                    clima,
                    apolice,
                    pergunta=pergunta.strip(),
                    historico=anteriores,
                )
            else:
                resposta = responder(pergunta, contexto, anteriores)
            hora = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%H:%M")
            mensagens = [
                *anteriores,
                {"role": "user", "content": pergunta.strip(), "hora": hora},
                {"role": "assistant", "content": resposta, "hora": hora},
            ]
            return (
                {
                    "codigo": codigo,
                    "cultura": cultura,
                    "modo": modo,
                    "mensagens": mensagens,
                },
                renderizar_conversa(mensagens),
                "",
                "",
            )
        except ConfiguracaoLangSmithError as exc:
            return no_update, no_update, str(exc), no_update
        except (requests.RequestException, sqlite3.Error) as exc:
            logger.error("Falha na consulta local do seguro: %s", type(exc).__name__)
            return (
                no_update,
                no_update,
                "Não foi possível consultar os dados do seguro ou do clima. Consulte os logs.",
                no_update,
            )
        except NotFoundError:
            logger.error("Modelo ou endpoint Groq indisponivel.")
            return (
                no_update,
                no_update,
                "Modelo ou endpoint Groq indisponível. Verifique GROQ_MODEL, "
                "a configuração da API e o acesso da conta.",
                no_update,
            )
        except (GroqError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            logger.error("Falha na conversa (%s): %s", modo, type(exc).__name__)
            if modo == "seguro":
                return (
                    no_update,
                    no_update,
                    "Não foi possível calcular a simulação de seguro. Consulte os logs.",
                    no_update,
                )
            return (
                no_update,
                no_update,
                "Não foi possível consultar a Groq. Verifique a configuração e os logs.",
                no_update,
            )

    return app


def main() -> None:
    """Inicia o painel localmente na porta configurada."""
    load_dotenv(ROOT / ".env", override=False)
    database = Path(os.environ.get("CALANGO_DB", str(DATABASE)))
    importar_municipios_carteira(database)
    garantir_municipio_padrao(database)
    preparar_carteira(database)
    app = criar_app(database)
    app.run(
        host=os.environ.get("DASH_HOST", "127.0.0.1"),
        port=int(os.environ.get("DASH_PORT", "8050")),
        debug=False,
    )


if __name__ == "__main__":
    main()
