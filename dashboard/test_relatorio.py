"""Testes da composicao e orquestracao do relatorio."""

import plotly.graph_objects as go
import pytest
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from dashboard import fluxo_relatorio as fluxo
from dashboard.relatorio import montar_html


@pytest.fixture
def snapshot():
    """Cria um recorte sintetico independente de dados reais."""
    dia = {
        "date": "2024-02-01",
        "precipitation_mm": 1,
        "temperature_mean_c": 24,
        "temperature_min_c": 18,
        "temperature_max_c": 30,
        "wind_speed_max_kmh": 20,
    }
    return {
        "contexto": {
            "municipio": "Cidade Exemplo",
            "uf": "MG",
            "cultura": "Soja",
            "clima": {
                "temperature_current_c": 25,
                "wind_speed_current_kmh": 7,
                "humidity_current_percent": 60,
                "rainfall_last_30d_mm": 100,
                "rainfall_next_7d_mm": 7,
                "daily_forecast": [dia],
            },
            "dia_comparado": dia,
            "referencia_estadual": {
                "temperatura_c": 22,
                "precipitacao_diaria_mm": 3,
            },
            "produtividade_unidade": "kg/ha",
            "produtividade_media_estadual": 3000,
            "produtividade_anos_validos": 1,
            "produtividade_anual": [
                {"ano": 2024, "rendimento": 3000, "unidade": "kg/ha"}
            ],
        },
        "capturado_em": "01/02/2024 12:00:00",
        "condicao_atual": "Chuva",
        "condicoes_previstas": ["Chuva"],
        "apolice": {
            "cultura": "Soja",
            "precipitacao_minima_mm": 5,
            "temperatura_maxima_c": 35,
            "valor_segurado": 3000,
        },
    }


def test_html_inclui_dados_graficos_e_escapa_analise(snapshot):
    """Inclui as secoes do painel e nao executa HTML retornado pelo agente."""
    figuras = [go.Figure() for _ in range(4)]
    html = montar_html(snapshot, '<script>alert("x")</script>', figuras)
    assert "&lt;script&gt;" in html
    assert '<script>alert("x")</script>' not in html
    for texto in (
        "Cidade Exemplo",
        "2024-02-01",
        "3000.0 kg/ha",
        "Chuva prevista em 7 dias",
        "2023 e 2025",
        "não é previsão municipal",
        "Alertas de risco simulados",
        "35.0 °C",
        "5.0 mm",
        "25.0 °C — Normal",
        "7.0 mm — Alerta",
        "Alerta — 10%: R$ 300.00",
        "30.0 °C — Alerta",
        "1.0 mm — Crítico",
    ):
        assert texto in html
    assert all(f'id="grafico-{i}"' in html for i in range(4))
    with pytest.raises(ValueError):
        montar_html(snapshot, "", figuras)


def test_analise_markdown_renderizada_sem_html_ou_recursos_inseguros(snapshot):
    """Renderiza Markdown e impede HTML, imagens e links nao seguros do agente."""
    analise = """### Condições

- **Chuva:** 5 mm
- Vento moderado

| Indicador | Valor |
|---|---|
| Temperatura | 23 °C |

<script>alert("x")</script>

![imagem](https://example.invalid/imagem.png)
[inseguro](javascript:alert(1)) e [fonte](https://example.org)
"""
    html = montar_html(snapshot, analise, [go.Figure() for _ in range(4)])

    assert "<h3>Condições</h3>" in html
    assert "<strong>Chuva:</strong>" in html
    assert "<li>" in html
    assert "<th>Indicador</th>" in html
    assert "<td>23 °C</td>" in html
    assert "&lt;script&gt;" in html
    assert '<script>alert("x")</script>' not in html
    assert "example.invalid/imagem.png" not in html
    assert 'href="javascript:' not in html
    assert 'href="https://example.org"' in html


def test_pdf_apresenta_analise_markdown_como_conteudo(snapshot):
    """Imprime a analise e verifica seu texto no PDF, sem acessar a rede."""
    from io import BytesIO

    analise = "### Condições\n\n- **Chuva:** 5 mm\n\n| Item | Valor |\n|---|---|\n| Vento | 10 km/h |"
    html = montar_html(snapshot, analise, [go.Figure() for _ in range(4)])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.route("**/*", lambda route: route.abort())
            page.set_content(html, wait_until="load")
            page.wait_for_function("window.relatorioPronto || window.relatorioErro")
            assert page.evaluate("window.relatorioErro || null") is None
            assert page.locator(".analise h3").inner_text() == "Condições"
            assert page.locator(".analise table td").all_inner_texts() == [
                "Vento",
                "10 km/h",
            ]
            pdf = page.pdf(format="A4", print_background=True)
        finally:
            browser.close()

    texto = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "Condições" in texto
    assert "Chuva:" in texto
    assert "10 km/h" in texto
    assert "### Condições" not in texto
    assert "**Chuva:**" not in texto
    assert "| Vento |" not in texto
    for trecho in (
        "Alertas de risco simulados",
        "35.0 °C",
        "7.0 mm",
        "300.00",
        "Crítico",
    ):
        assert trecho in texto


def test_alerta_diario_sem_temperatura_maxima(snapshot):
    """Mostra temperatura indisponivel sem inventar classificacao."""
    snapshot["contexto"]["clima"]["daily_forecast"][0]["temperature_max_c"] = None
    html = montar_html(snapshot, "Análise.", [go.Figure() for _ in range(4)])
    assert "<td>Indisponível</td><td>1.0 mm — Crítico</td>" in html


def test_encadeamento_e_erro_interrompem_antes_do_pdf(monkeypatch, snapshot):
    """O fluxo chama cada etapa em sequencia e interrompe em falha do agente."""
    chamadas = []
    monkeypatch.setattr(
        fluxo, "recuperar_dados", lambda identificador: (snapshot, ["figura"])
    )

    def redigir(dados):
        chamadas.append("agente")
        raise ValueError("erro simulado")

    monkeypatch.setattr(fluxo, "redigir_analise", redigir)
    monkeypatch.setattr(fluxo, "gerar_documento", lambda *args: chamadas.append("pdf"))
    with pytest.raises(ValueError, match="erro simulado"):
        fluxo.fluxo_relatorio.fn("id")
    assert chamadas == ["agente"]


def test_agente_recebe_somente_contexto_selecionado(monkeypatch, snapshot):
    """Nao envia coordenadas nem metadados do mapa ao agente."""
    snapshot["latitude"] = -19
    snapshot["longitude"] = -43
    recebido = {}

    def responder(pergunta, contexto, *, origem):
        assert origem == "relatorio"
        recebido.update(contexto)
        return "Análise."

    monkeypatch.setattr(fluxo, "responder", responder)
    assert fluxo.redigir_analise.fn(snapshot["contexto"]) == "Análise."
    assert recebido == snapshot["contexto"]
    assert "latitude" not in recebido
    assert "apolice" not in recebido
    assert "valor_segurado" not in recebido


def test_dados_temporarios_sao_removidos_em_falha(monkeypatch, snapshot):
    """Nao mantem snapshots em memoria se a execucao Prefect falhar."""
    monkeypatch.setenv("PREFECT_API_URL", "http://prefect-teste/api")

    def falhar(identificador):
        assert fluxo._snapshots[identificador][0] == snapshot
        raise RuntimeError("erro simulado")

    monkeypatch.setattr(fluxo, "fluxo_relatorio", falhar)
    with pytest.raises(RuntimeError, match="erro simulado"):
        fluxo.executar_fluxo(snapshot, [])
    assert fluxo._snapshots == {}


def test_exige_configuracao_prefect(monkeypatch, snapshot):
    """Nao cria servidor Prefect temporario quando falta configuracao."""
    monkeypatch.delenv("PREFECT_API_URL", raising=False)
    with pytest.raises(RuntimeError, match="PREFECT_API_URL"):
        fluxo.executar_fluxo(snapshot, [])
