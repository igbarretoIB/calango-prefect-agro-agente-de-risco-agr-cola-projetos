"""Monta e imprime o relatorio com os dados e graficos do painel."""

import base64
import json
from datetime import datetime
from html import escape, unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import markdown
import plotly.graph_objects as go
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright
from plotly.offline import get_plotlyjs

from dashboard.servicos import desvio
from src.risco import avaliar_risco, classificar_precipitacao, classificar_temperatura

LOGO = Path(__file__).parent / "assets" / "logo_calango_agro.png"


class _SegurancaMarkdown(Treeprocessor):
    def run(self, root):
        for elemento in root.iter():
            if elemento.tag == "img":
                texto = elemento.get("alt", "")
                elemento.tag = "span"
                elemento.attrib.clear()
                elemento.text = texto
            elif elemento.tag == "a":
                url = unescape(elemento.get("href", ""))
                try:
                    partes = urlsplit(url)
                    segura = (
                        partes.scheme.lower() in {"http", "https"}
                        and bool(partes.netloc)
                        and not any(c.isspace() or ord(c) < 32 for c in url)
                        and "\\" not in url
                    )
                except ValueError:
                    segura = False
                if not segura:
                    elemento.tag = "span"
                    elemento.attrib.clear()


class _ExtensaoSeguranca(Extension):
    def extendMarkdown(self, md):
        md.treeprocessors.register(_SegurancaMarkdown(md), "seguranca", 5)


def _analise_html(analise: str) -> str:
    return markdown.markdown(
        escape(analise, quote=False),
        extensions=["tables", "fenced_code", "sane_lists", _ExtensaoSeguranca()],
    )


def _valor(valor: float | None, unidade: str) -> str:
    return f"{valor:.1f} {unidade}" if valor is not None else "Indisponível"


def _tabela(cabecalhos: list[str], linhas: list[list[Any]]) -> str:
    cabecalho = "".join(f"<th>{escape(str(item))}</th>" for item in cabecalhos)
    corpo = "".join(
        "<tr>" + "".join(f"<td>{escape(str(item))}</td>" for item in linha) + "</tr>"
        for linha in linhas
    )
    return f"<table><thead><tr>{cabecalho}</tr></thead><tbody>{corpo}</tbody></table>"


def montar_html(snapshot: dict, analise: str, figuras: list[go.Figure]) -> str:
    """Monta o relatorio a partir do mesmo recorte exibido no painel.

    Args:
        snapshot: Contexto selecionado e descricoes meteorologicas.
        analise: Texto do agente a ser apresentado como conteudo nao confiavel.
        figuras: Mapa e tres graficos produzidos pelas funcoes do painel.

    Returns:
        HTML autonomo para impressao.

    Raises:
        ValueError: Se a analise ou a quantidade de graficos for invalida.
    """
    if not analise.strip() or len(figuras) != 4:
        raise ValueError("A análise e os quatro gráficos são obrigatórios.")
    contexto = snapshot["contexto"]
    clima = contexto["clima"]
    apolice = snapshot["apolice"]
    dia = contexto["dia_comparado"]
    referencia = contexto["referencia_estadual"]
    unidade = contexto["produtividade_unidade"] or ""
    atual = [
        ["Condição atual", snapshot["condicao_atual"]],
        ["Temperatura atual", _valor(clima["temperature_current_c"], "°C")],
        ["Umidade atual", _valor(clima.get("humidity_current_percent"), "%")],
        ["Vento atual", _valor(clima.get("wind_speed_current_kmh"), "km/h")],
        ["Chuva prevista em 7 dias", _valor(clima["rainfall_next_7d_mm"], "mm")],
        [
            "Rendimento estadual médio",
            _valor(contexto["produtividade_media_estadual"], unidade),
        ],
    ]
    previsao = [
        [
            item["date"],
            descricao,
            _valor(item.get("temperature_min_c"), "°C"),
            _valor(item.get("temperature_max_c"), "°C"),
            _valor(item.get("temperature_mean_c"), "°C"),
            _valor(item["precipitation_mm"], "mm"),
            _valor(item.get("wind_speed_max_kmh"), "km/h"),
        ]
        for item, descricao in zip(
            clima["daily_forecast"], snapshot["condicoes_previstas"], strict=True
        )
    ]
    rendimentos = [
        [linha["ano"], _valor(linha["rendimento"], linha["unidade"] or "")]
        for linha in contexto["produtividade_anual"]
    ]
    minimo = apolice["precipitacao_minima_mm"]
    maximo = apolice["temperatura_maxima_c"]
    temperatura, chuva, nivel, fator = avaliar_risco(
        clima["temperature_current_c"], clima["rainfall_next_7d_mm"], maximo, minimo
    )
    alertas = [
        ["Limite máximo de temperatura", _valor(maximo, "°C")],
        ["Limite mínimo de precipitação", _valor(minimo, "mm")],
        [
            "Temperatura atual",
            f"{_valor(clima['temperature_current_c'], '°C')} — {temperatura}",
        ],
        [
            "Chuva prevista em 7 dias",
            f"{_valor(clima['rainfall_next_7d_mm'], 'mm')} — {chuva}",
        ],
        ["Valor segurado simulado", f"R$ {apolice['valor_segurado']:.2f}"],
        [
            "Pior status e indenização simulada",
            f"{nivel} — {fator:.0%}: R$ {apolice['valor_segurado'] * fator:.2f}",
        ],
    ]
    alertas_diarios = [
        [
            item["date"],
            (
                f"{_valor(item['temperature_max_c'], '°C')} — "
                f"{classificar_temperatura(item['temperature_max_c'], maximo)}"
                if item.get("temperature_max_c") is not None
                else "Indisponível"
            ),
            f"{_valor(item['precipitation_mm'], 'mm')} — "
            f"{classificar_precipitacao(item['precipitation_mm'], minimo)}",
        ]
        for item in clima["daily_forecast"]
    ]
    graficos = []
    for figura in figuras:
        grafico = go.Figure(figura)
        grafico.update_layout(width=680, height=350, autosize=False)
        graficos.append(json.loads(grafico.to_json()))
    graficos_json = json.dumps(graficos, ensure_ascii=True).replace("<", "\\u003c")
    logo = base64.b64encode(LOGO.read_bytes()).decode("ascii")
    data = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")
    nome = escape(str(contexto["municipio"]))
    uf = escape(str(contexto["uf"]))
    cultura = escape(str(contexto["cultura"]))
    desvios = _tabela(
        ["Indicador", "Comparação"],
        [
            [
                "Temperatura diária",
                desvio(
                    dia.get("temperature_mean_c"), referencia["temperatura_c"], "°C"
                ),
            ],
            [
                "Precipitação diária",
                desvio(
                    dia["precipitation_mm"],
                    referencia["precipitacao_diaria_mm"],
                    "mm/dia",
                ),
            ],
        ],
    )
    return f"""<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<style>
@page {{ size: A4; margin: 15mm; }}
body {{ font: 10pt Arial, sans-serif; color: #17362a; line-height: 1.4; }}
h1, h2 {{ color: #216b47; break-after: avoid; }}
h1 {{ font-size: 20pt; }} h2 {{ font-size: 14pt; margin-top: 20pt; }}
header {{ display: flex; align-items: center; gap: 20px; }}
header img {{ width: 110px; height: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8pt; }}
th, td {{ border: 1px solid #cbd9ce; padding: 5px; text-align: left; }}
th {{ background: #e7f2e9; }} tr {{ break-inside: avoid; }}
.aviso {{ background: #fff5dc; padding: 10px; border-left: 4px solid #d49b3a; }}
.analise {{ overflow-wrap: anywhere; }}
.analise h1, .analise h2, .analise h3, .analise h4 {{ break-after: avoid; }}
.analise pre {{ white-space: pre-wrap; }}
.analise table {{ margin: 8pt 0; }}
.grafico {{ width: 680px; height: 350px; break-inside: avoid; }}
</style></head><body>
<header><img src="data:image/png;base64,{logo}" alt="Calango Agro">
<div><h1>Relatório técnico agroclimático</h1><p>{nome} / {uf} — {cultura}<br>
Gerado em {data} · Dados carregados em {escape(snapshot["capturado_em"])}</p></div></header>
<p class="aviso">Análise gerada por inteligência artificial para apoio e revisão humana.
Não constitui laudo pericial assinado, diagnóstico agronômico, previsão municipal de
produtividade ou decisão de seguro.</p>
<h2>1. Análise do agente</h2><div class="analise">{_analise_html(analise)}</div>
<h2>2. Condições e indicadores</h2>{_tabela(["Informação", "Valor"], atual)}
<h3>Comparação climática — {escape(dia["date"])}</h3>{desvios}
<p>Média estadual de rendimento: {contexto["produtividade_anos_validos"]} ano(s)
com valor positivo entre 2023 e 2025; não é previsão municipal.</p>
<h2>3. Alertas de risco simulados</h2>{_tabela(["Indicador", "Resultado"], alertas)}
<p>O resumo compara a temperatura atual e a chuva prevista acumulada dos sete dias,
incluindo hoje. A tabela diária compara a temperatura máxima e a chuva previstas
com os mesmos limites simulados.</p>
{_tabela(["Data", "Temperatura máxima prevista", "Chuva diária prevista"], alertas_diarios)}
<p class="aviso">Valores e limites aleatórios para demonstração; não representam
contrato ou pagamento. As chuvas são previsões, inclusive para hoje.</p>
<h2>4. Previsão diária</h2>{_tabela(["Data", "Condição", "Mín.", "Máx.", "Média", "Chuva", "Vento máx."], previsao)}
<h2>5. Visualizações do painel</h2>
<h3>Mapa do município</h3><div id="grafico-0" class="grafico"></div>
<p>Ponto representativo municipal; mapa OpenStreetMap.</p>
<h3>Temperatura e precipitação</h3><div id="grafico-1" class="grafico"></div>
<h3>Vento máximo diário</h3><div id="grafico-2" class="grafico"></div>
<h3>Rendimento estadual anual</h3><div id="grafico-3" class="grafico"></div>
<h2>6. Rendimento estadual por ano</h2>{_tabela(["Ano", "Rendimento estadual"], rendimentos)}
<h2>7. Fontes e limitações</h2>
<p>Open-Meteo: condições climáticas modeladas e previsão, fuso America/Sao_Paulo.
A temperatura e comparada com a média mensal histórica estadual dos municípios
de 1975–2024. A referência diária de chuva é a média mensal dividida pelo número
de dias do mês, não uma normal diária observada.</p>
<p>IBGE — Produção Agrícola Municipal: rendimento estadual, não medição ou
previsão municipal; os dados do último ano divulgado podem ser preliminares.
Desvios não constituem diagnóstico agronômico ou decisão de seguro.</p>
<script>{get_plotlyjs()}</script><script>
const figuras = {graficos_json};
Promise.all(figuras.map((figura, i) => Plotly.newPlot(
  `grafico-${{i}}`, figura.data, figura.layout, {{staticPlot: true}}
))).then(() => {{ window.relatorioPronto = true; }})
  .catch((erro) => {{ window.relatorioErro = String(erro); }});
</script></body></html>"""


def gerar_pdf(snapshot: dict, analise: str, figuras: list[go.Figure]) -> bytes:
    """Renderiza o relatorio e seus graficos em PDF usando Chromium local.

    Args:
        snapshot: Dados assinados do painel.
        analise: Analise textual gerada pelo agente.
        figuras: Mapa e graficos do painel.

    Returns:
        Conteudo binario do PDF.

    Raises:
        RuntimeError: Se o navegador nao conseguir renderizar os graficos ou mapa.
    """
    html = montar_html(snapshot, analise, figuras)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
        )
        try:
            page = browser.new_page(viewport={"width": 900, "height": 900})
            tiles = []
            page.on(
                "response",
                lambda response: (
                    tiles.append(response.status)
                    if "tile.openstreetmap.org/" in response.url
                    else None
                ),
            )
            page.set_content(html, wait_until="load", timeout=60000)
            page.wait_for_function(
                "window.relatorioPronto || window.relatorioErro", timeout=60000
            )
            erro = page.evaluate("window.relatorioErro || null")
            if erro:
                raise RuntimeError(
                    "Não foi possível renderizar os gráficos do relatório."
                )
            try:
                page.wait_for_load_state("networkidle", timeout=30000)
            except PlaywrightTimeoutError as exc:
                raise RuntimeError("O mapa não terminou de carregar.") from exc
            if not any(status == 200 for status in tiles):
                raise RuntimeError("Não foi possível carregar o mapa OpenStreetMap.")
            return page.pdf(
                format="A4", print_background=True, prefer_css_page_size=True
            )
        finally:
            browser.close()
