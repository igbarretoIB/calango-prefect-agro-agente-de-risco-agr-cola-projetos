"""Gera um PDF A4 a partir de um arquivo Markdown usando Microsoft Edge."""

from __future__ import annotations

import argparse
from datetime import date
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unicodedata
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

CSS = """
@page {
    size: A4;
    margin: 15mm 14mm 17mm;
    @bottom-right {
        content: counter(page);
        color: #64748b;
        font-family: "Segoe UI", Arial, sans-serif;
        font-size: 8pt;
    }
}
@page:first {
    @bottom-right { content: none; }
}
* { box-sizing: border-box; }
body {
    font-family: "Segoe UI", Arial, sans-serif;
    color: #202936;
    font-size: 9pt;
    line-height: 1.42;
}
h1, h2, h3, h4 {
    color: #173a56;
    line-height: 1.2;
    break-after: avoid-page;
}
h1 {
    font-size: 19pt;
    break-before: page;
    margin-top: 0;
}
h2 { font-size: 14pt; margin-top: 18pt; }
h3 { font-size: 11pt; margin-top: 14pt; }
p, li { orphans: 3; widows: 3; }
pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    word-break: break-word;
    background: #f3f5f7;
    border: 1px solid #d5dbe1;
    border-radius: 3px;
    padding: 7px;
    font-size: 7.2pt;
    line-height: 1.28;
    break-inside: auto;
}
code { font-family: Consolas, "Courier New", monospace; font-size: .92em; }
table {
    width: 100%;
    border-collapse: collapse;
    font-size: 8pt;
    break-inside: auto;
}
th, td {
    border: 1px solid #b8c2cc;
    padding: 4px 6px;
    text-align: left;
    vertical-align: top;
}
th { background: #eaf0f5; }
img {
    display: block;
    max-width: 100%;
    max-height: 225mm;
    object-fit: contain;
    margin: 8px auto;
    break-inside: avoid;
}
blockquote {
    margin-left: 0;
    padding: 4px 10px;
    border-left: 3px solid #8da7bd;
    color: #485664;
}
a { color: #155e9b; text-decoration: none; }
hr { border: 0; border-top: 1px solid #ccd4dc; }
.toc {
    break-after: page;
    page-break-after: always;
}
.toc h1 {
    font-size: 18pt;
    break-before: auto;
    margin: 0 0 12pt;
}
.toc-columns {
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: 9mm;
}
.toc-list {
    list-style: none;
    margin: 0;
    padding: 0;
}
.toc-item {
    display: flex;
    align-items: baseline;
    gap: 4px;
    font-size: 7.2pt;
    line-height: 1.2;
    margin: 2.5pt 0;
    break-inside: avoid;
}
.toc-item.level-1 {
    font-weight: 600;
    margin-top: 5pt;
}
.toc-item.level-2 { padding-left: 8px; }
.toc-item a { color: #202936; }
.toc-leader {
    border-bottom: 1px dotted #98a4af;
    flex: 1;
    min-width: 5px;
}
.toc-page {
    min-width: 2.5em;
    text-align: right;
    font-variant-numeric: tabular-nums;
}
.cover {
    display: flex;
    flex-direction: column;
    min-height: 250mm;
    break-after: page;
    page-break-after: always;
}
.cover-logos {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin: 8mm 4mm 0;
}
.cover-logos img {
    display: block;
    height: auto;
    object-fit: contain;
    margin: 0;
}
.cover-calango-logo {
    width: 58mm;
    max-height: 28mm;
}
.cover-university-logo {
    width: 35mm;
    max-height: 20mm;
}
.cover-institution {
    margin-top: 16mm;
    text-align: center;
    font-size: 10pt;
    line-height: 1.55;
}
.cover-title {
    max-width: 155mm;
    margin: 17mm auto 0;
    color: #173a56;
    font-size: 22pt;
    font-weight: 700;
    line-height: 1.2;
    text-align: center;
}
.cover-author {
    margin-top: 9mm;
    text-align: center;
    font-size: 10pt;
}
.mermaid-diagram {
    display: block;
    width: 100%;
    max-height: 225mm;
    margin: 10pt auto;
    break-inside: avoid-page;
}
"""

MERMAID_BLOCK_PATTERN = re.compile(r"(?ms)^```mermaid\s*\n(?P<source>.*?)^```\s*$")
FLOWCHART_EDGE_PATTERN = re.compile(
    r'^\s*([A-Za-z0-9_]+)(?:\["([^"]+)"\])?\s*-->\s*'
    r'(?:\|"([^"]+)"\|\s*)?'
    r'([A-Za-z0-9_]+)(?:\["([^"]+)"\])?\s*$'
)


def find_edge(explicit_path: str | None = None) -> Path:
    """Localiza o executável do Edge no caminho ou nos locais padrão.

    Args:
        explicit_path: Caminho ou nome opcional do executável.

    Returns:
        Caminho absoluto do executável Microsoft Edge.

    Raises:
        FileNotFoundError: Se nenhum executável puder ser localizado.
    """
    if explicit_path:
        discovered = shutil.which(explicit_path)
        candidate = Path(discovered or explicit_path).expanduser()
        if candidate.is_file():
            return candidate.resolve()
        raise FileNotFoundError(f"Executável do Edge não encontrado: {explicit_path}")

    discovered = shutil.which("msedge") or shutil.which("msedge.exe")
    if discovered:
        return Path(discovered).resolve()

    candidates = []
    for variable in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base_directory = os.environ.get(variable)
        if base_directory:
            candidates.append(
                Path(base_directory)
                / "Microsoft"
                / "Edge"
                / "Application"
                / "msedge.exe"
            )
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    raise FileNotFoundError(
        "Microsoft Edge não encontrado. Informe o executável com --edge."
    )


@dataclass(frozen=True)
class Heading:
    """Armazena um título Markdown incluído no sumário.

    Attributes:
        identifier: Âncora HTML associada ao título.
        title: Texto visível do título.
        level: Nível do cabeçalho Markdown.
    """

    identifier: str
    title: str
    level: int


def build_cover(
    title: str,
    author: str,
    cover_date: str,
) -> str:
    """Cria a capa acadêmica com as marcas Calango Agro e PUC Minas.

    Args:
        title: Título principal do relatório.
        author: Nome apresentado como autor.
        cover_date: Data exibida na capa.

    Returns:
        HTML da seção de capa.

    Raises:
        FileNotFoundError: Se algum dos logos necessários não existir.
    """
    assets = Path(__file__).resolve().parent / "assets"
    calango_logo = assets / "logo_calango_agro.png"
    university_logo = assets / "Brasão_PUC_Minas.png"
    for logo in (calango_logo, university_logo):
        if not logo.is_file():
            raise FileNotFoundError(f"Logo da capa não encontrado: {logo}")

    return (
        '<section class="cover" aria-label="Capa">'
        '<div class="cover-logos">'
        f'<img class="cover-calango-logo" src="{calango_logo.as_uri()}" '
        'alt="Calango Agro — Seguros Agrícolas">'
        f'<img class="cover-university-logo" src="{university_logo.as_uri()}" '
        'alt="PUC Minas">'
        "</div>"
        '<div class="cover-institution">'
        "<strong>PONTIFÍCIA UNIVERSIDADE CATÓLICA DE MINAS GERAIS</strong><br>"
        "ENGENHARIA DE INTELIGÊNCIA ARTIFICIAL E MLOPS<br>"
        "Disciplina: Orquestração de Workflows<br>"
        "Professor: Reinaldo Carlos Mendes"
        "</div>"
        f'<div class="cover-title">{escape(title)}</div>'
        '<div class="cover-author">'
        f"<strong>Autor:</strong> {escape(author)}<br>"
        f"<strong>Data:</strong> {escape(cover_date)}"
        "</div>"
        "</section>"
    )


def render_mermaid_flowchart(source: str, marker_id: str) -> str:
    """Renderiza como SVG o subconjunto Mermaid ``flowchart LR`` suportado.

    Args:
        source: Código Mermaid com nós, conexões e rótulos.
        marker_id: Identificador único do marcador de seta SVG.

    Returns:
        Marcação SVG do diagrama.

    Raises:
        ValueError: Se houver sintaxe não suportada, nenhum arco ou ciclo.
    """
    lines = [line.strip() for line in source.strip().splitlines() if line.strip()]
    if not lines or not re.fullmatch(r"(?:flowchart|graph)\s+LR", lines[0]):
        raise ValueError("O PDF aceita atualmente diagramas Mermaid flowchart LR.")

    labels: dict[str, str] = {}
    edges: list[tuple[str, str, str | None]] = []
    for line in lines[1:]:
        match = FLOWCHART_EDGE_PATTERN.fullmatch(line)
        if match is None:
            raise ValueError(f"Linha Mermaid não suportada pelo gerador: {line}")

        source_id, source_label, edge_label, target_id, target_label = match.groups()
        labels.setdefault(source_id, source_id)
        labels.setdefault(target_id, target_id)
        if source_label:
            labels[source_id] = source_label
        if target_label:
            labels[target_id] = target_label
        edges.append((source_id, target_id, edge_label))

    if not edges:
        raise ValueError("O diagrama Mermaid precisa conter ao menos uma conexão.")

    adjacency = {node: [] for node in labels}
    indegree = {node: 0 for node in labels}
    for source_id, target_id, _ in edges:
        adjacency[source_id].append(target_id)
        indegree[target_id] += 1

    depth = {node: 0 for node in labels}
    ready = [node for node in labels if indegree[node] == 0]
    visited = 0
    while ready:
        node = ready.pop(0)
        visited += 1
        for target_id in adjacency[node]:
            depth[target_id] = max(depth[target_id], depth[node] + 1)
            indegree[target_id] -= 1
            if indegree[target_id] == 0:
                ready.append(target_id)
    if visited != len(labels):
        raise ValueError("O diagrama Mermaid contém um ciclo não suportado.")

    layers: dict[int, list[str]] = {}
    for node in labels:
        layers.setdefault(depth[node], []).append(node)

    node_width = 190
    node_height = 68
    horizontal_gap = 70
    margin_x = 35
    margin_y = 55
    long_edge_indexes = [
        index
        for index, (source_id, target_id, _) in enumerate(edges)
        if depth[target_id] - depth[source_id] > 1
    ]
    lane_gap = 30
    width = (
        margin_x * 2
        + len(layers) * node_width
        + max(0, len(layers) - 1) * horizontal_gap
    )
    height = max(
        600,
        max(map(len, layers.values())) * 145
        + margin_y * 2
        + len(long_edge_indexes) * lane_gap,
    )
    positions: dict[str, tuple[float, float]] = {}
    for layer_index, nodes in layers.items():
        column_x = margin_x + layer_index * (node_width + horizontal_gap)
        available_height = height - margin_y * 2 - len(long_edge_indexes) * lane_gap
        for node_index, node in enumerate(nodes):
            center_y = margin_y + available_height * (node_index + 0.5) / len(nodes)
            positions[node] = (column_x, center_y)
    long_edge_lanes = {
        edge_index: height - margin_y - (lane_index + 0.5) * lane_gap
        for lane_index, edge_index in enumerate(long_edge_indexes)
    }

    svg = [
        f'<svg class="mermaid-diagram" xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Diagrama da arquitetura distribuída do Airflow">',
        "<defs>",
        f'<marker id="{marker_id}" markerWidth="10" markerHeight="8" '
        'refX="9" refY="4" orient="auto" markerUnits="strokeWidth">',
        '<path d="M0,0 L10,4 L0,8 z" fill="#62788c"/>',
        "</marker>",
        "</defs>",
    ]
    for edge_index, (source_id, target_id, _) in enumerate(edges):
        source_x, source_y = positions[source_id]
        target_x, target_y = positions[target_id]
        start_x = source_x + node_width
        end_x = target_x
        if edge_index in long_edge_lanes:
            lane_y = long_edge_lanes[edge_index]
            path = (
                f"M{start_x:.1f},{source_y:.1f} "
                f"C{start_x + 28:.1f},{source_y:.1f} "
                f"{start_x + 28:.1f},{lane_y:.1f} {start_x + 45:.1f},{lane_y:.1f} "
                f"L{end_x - 45:.1f},{lane_y:.1f} "
                f"C{end_x - 28:.1f},{lane_y:.1f} "
                f"{end_x - 28:.1f},{target_y:.1f} {end_x:.1f},{target_y:.1f}"
            )
        else:
            control_x = (start_x + end_x) / 2
            path = (
                f"M{start_x:.1f},{source_y:.1f} "
                f"C{control_x:.1f},{source_y:.1f} "
                f"{control_x:.1f},{target_y:.1f} {end_x:.1f},{target_y:.1f}"
            )
        svg.append(
            f'<path d="{path}" fill="none" stroke="#62788c" stroke-width="2" '
            f'marker-end="url(#{marker_id})"/>'
        )
    for edge_index, (source_id, target_id, edge_label) in enumerate(edges):
        if not edge_label:
            continue
        source_x, source_y = positions[source_id]
        target_x, target_y = positions[target_id]
        label_x = (source_x + node_width + target_x) / 2
        label_y = (
            long_edge_lanes[edge_index] - 7
            if edge_index in long_edge_lanes
            else (source_y + target_y) / 2 - 7
        )
        label_width = max(72, len(edge_label) * 8 + 12)
        svg.extend(
            [
                f'<rect x="{label_x - label_width / 2:.1f}" '
                f'y="{label_y - 12:.1f}" width="{label_width}" height="18" '
                'rx="3" fill="#ffffff"/>',
                f'<text x="{label_x:.1f}" y="{label_y:.1f}" '
                'text-anchor="middle" font-family="Arial, sans-serif" '
                f'font-size="14" fill="#485664">{escape(edge_label)}</text>',
            ]
        )
    for node, label in labels.items():
        x, center_y = positions[node]
        text_lines = textwrap.wrap(label, width=19) or [label]
        first_line_y = center_y - (len(text_lines) - 1) * 8 + 4
        svg.extend(
            [
                f'<rect x="{x:.1f}" y="{center_y - node_height / 2:.1f}" '
                f'width="{node_width}" height="{node_height}" rx="9" '
                'fill="#eef4f8" stroke="#2d5b78" stroke-width="2"/>',
            ]
        )
        for line_index, text_line in enumerate(text_lines):
            svg.append(
                f'<text x="{x + node_width / 2:.1f}" '
                f'y="{first_line_y + line_index * 16:.1f}" '
                'text-anchor="middle" font-family="Arial, sans-serif" '
                f'font-size="16" font-weight="600" fill="#173a56">'
                f"{escape(text_line)}</text>"
            )
    svg.append("</svg>")
    return "\n".join(svg)


def render_mermaid_blocks(markdown_text: str) -> str:
    """Substitui blocos Mermaid suportados por SVG antes da conversão.

    Args:
        markdown_text: Documento Markdown original.

    Returns:
        Markdown com cada bloco Mermaid renderizado como SVG inline.
    """
    diagram_number = 0

    def replace_block(match: re.Match[str]) -> str:
        """Renderiza um bloco Mermaid encontrado no documento.

        Args:
            match: Bloco Markdown capturado pelo padrão Mermaid.

        Returns:
            SVG do bloco, delimitado por linhas em branco.
        """
        nonlocal diagram_number
        diagram_number += 1
        return (
            "\n\n"
            + render_mermaid_flowchart(
                match.group("source"),
                marker_id=f"mermaid-arrow-{diagram_number}",
            )
            + "\n\n"
        )

    return MERMAID_BLOCK_PATTERN.sub(replace_block, markdown_text)


def collect_headings(tokens: list[dict[str, Any]]) -> list[Heading]:
    """Coleta títulos de nível 1 e 2 gerados pela extensão TOC.

    Args:
        tokens: Tokens hierárquicos produzidos pelo parser Markdown.

    Returns:
        Títulos incluídos no documento, na ordem em que aparecem.
    """
    headings = []
    for token in tokens:
        level = int(token["level"])
        if level <= 2:
            headings.append(
                Heading(
                    identifier=str(token["id"]),
                    title=str(token["name"]),
                    level=level,
                )
            )
        if level == 1:
            headings.extend(collect_headings(token.get("children", [])))
    return headings


def build_toc(
    headings: list[Heading],
    page_numbers: dict[str, int],
) -> str:
    """Monta o sumário em duas colunas com links e páginas.

    Args:
        headings: Títulos a incluir no sumário.
        page_numbers: Mapa entre âncoras de título e páginas físicas.

    Returns:
        HTML da seção de sumário.
    """
    entries = []
    for heading in headings:
        page = page_numbers.get(heading.identifier, 888)
        entries.append(
            f'<li class="toc-item level-{heading.level}">'
            f'<a href="#{escape(heading.identifier, quote=True)}">'
            f"{escape(heading.title)}</a>"
            '<span class="toc-leader"></span>'
            f'<span class="toc-page">{page}</span>'
            "</li>"
        )

    midpoint = (len(entries) + 1) // 2
    columns = (entries[:midpoint], entries[midpoint:])
    lists = "".join(
        '<ol class="toc-list">{}</ol>'.format("".join(column)) for column in columns
    )
    return (
        '<section class="toc" aria-label="Sumário">'
        "<h1>Sumário</h1>"
        f'<div class="toc-columns">{lists}</div>'
        "</section>"
    )


def markdown_to_html(
    markdown_text: str,
    base_uri: str,
    page_numbers: dict[str, int],
) -> tuple[str, list[Heading]]:
    """Converte Markdown e acrescenta capa e sumário ao HTML.

    Args:
        markdown_text: Texto de origem do relatório.
        base_uri: URI usada para resolver imagens e links relativos.
        page_numbers: Mapa de páginas usado para montar o sumário.

    Returns:
        Tupla com o HTML completo e os títulos do conteúdo.

    Raises:
        RuntimeError: Se Markdown estiver indisponível ou a paginação não
            puder ser preparada.
        ValueError: Se o documento não contiver um título de nível 1.
    """
    try:
        import markdown
    except ImportError as exc:
        raise RuntimeError(
            "Dependência ausente. Execute: "
            "python -m pip install -r pdf/requirements.txt"
        ) from exc

    author_match = re.search(r"(?m)^\*\*Autor:\*\*\s*(.+?)\s*$", markdown_text)
    date_match = re.search(r"(?m)^\*\*Data:\*\*\s*(.+?)\s*$", markdown_text)
    author = (
        author_match.group(1).strip()
        if author_match
        else "Igor Augusto Campos Barreto"
    )
    cover_date = (
        date_match.group(1).strip()
        if date_match
        else date.today().strftime("%d/%m/%Y")
    )
    body_markdown = re.sub(
        r"(?m)^\*\*(?:Projeto|Autor|Data|Disciplina):\*\*.*(?:\r?\n|$)",
        "",
        markdown_text,
    )
    parser = markdown.Markdown(extensions=["extra", "toc", "sane_lists"])
    body = parser.convert(render_mermaid_blocks(body_markdown))
    headings = collect_headings(parser.toc_tokens)
    title_heading = next((heading for heading in headings if heading.level == 1), None)
    if title_heading is None:
        raise ValueError("O Markdown precisa ter ao menos um título de nível 1.")

    marker = f'<h1 id="{escape(title_heading.identifier, quote=True)}"'
    if marker not in body:
        raise RuntimeError("Não foi possível localizar o título da capa no HTML.")
    title_start = body.index(marker)
    title_end = body.index("</h1>", title_start) + len("</h1>")
    body = body[:title_start] + body[title_end:]

    content_headings = [
        heading for heading in headings if heading.identifier != title_heading.identifier
    ]
    cover_html = build_cover(title_heading.title, author, cover_date)
    toc_html = build_toc(content_headings, page_numbers)
    body = cover_html + toc_html + body

    return (
        "<!doctype html>\n"
        '<html lang="pt-BR">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        f'<base href="{base_uri}">\n'
        "<title>Relatório</title>\n"
        f"<style>{CSS}</style>\n"
        "</head>\n"
        f"<body>{body}</body>\n"
        "</html>\n",
        content_headings,
    )


def normalize_text(text: str) -> str:
    """Normaliza texto para comparação sem diferenças de caixa ou espaços.

    Args:
        text: Texto original extraído ou esperado.

    Returns:
        Texto normalizado em Unicode, minúsculas e espaços simples.
    """
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(normalized.split())


def extract_page_numbers(
    pdf_path: Path,
    headings: list[Heading],
) -> dict[str, int]:
    """Localiza títulos no PDF e retorna as páginas físicas.

    Args:
        pdf_path: Caminho do arquivo PDF renderizado.
        headings: Títulos que devem ser localizados no texto do PDF.

    Returns:
        Mapa entre âncoras dos títulos e números de página, iniciados em 1.

    Raises:
        RuntimeError: Se faltar a dependência, o PDF não tiver conteúdo
            suficiente ou algum título não for encontrado.
    """
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "Dependência ausente. Execute: "
            "python -m pip install -r pdf/requirements.txt"
        ) from exc

    reader = PdfReader(str(pdf_path))
    page_texts = [normalize_text(page.extract_text() or "") for page in reader.pages]
    if len(page_texts) < 3:
        raise RuntimeError("O PDF precisa conter sumário e conteúdo.")

    page_numbers = {}
    first_content_page = 2
    last_match = first_content_page
    for heading in headings:
        title = normalize_text(heading.title)
        match = next(
            (
                page_index
                for page_index in range(last_match, len(page_texts))
                if title in page_texts[page_index]
            ),
            None,
        )
        if match is None:
            raise RuntimeError(
                f"Não foi possível localizar o título no PDF: {heading.title}"
            )
        page_numbers[heading.identifier] = match + 1
        last_match = match

    return page_numbers


def render_html_to_pdf(
    html_path: Path,
    pdf_path: Path,
    edge_path: Path,
    profile_path: Path,
) -> None:
    """Imprime HTML em PDF usando um perfil temporário e isolado do Edge.

    Args:
        html_path: HTML de entrada.
        pdf_path: Destino do PDF.
        edge_path: Executável Microsoft Edge.
        profile_path: Diretório de perfil de navegador exclusivo da execução.

    Raises:
        RuntimeError: Se o Edge falhar ou não produzir um PDF válido.
        subprocess.TimeoutExpired: Se a renderização exceder o timeout.
    """
    command = [
        str(edge_path),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--user-data-dir={profile_path}",
        f"--print-to-pdf={pdf_path}",
        html_path.as_uri(),
    ]
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"Edge encerrou com código {result.returncode}. {details}")
    if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        raise RuntimeError("Edge terminou sem gerar um arquivo PDF válido.")


def generate_pdf(
    markdown_path: Path,
    output_path: Path,
    edge_path: Path,
) -> Path:
    """Gera o PDF e substitui a saída após uma exportação bem-sucedida.

    Args:
        markdown_path: Caminho do Markdown de entrada.
        output_path: Caminho do PDF final.
        edge_path: Caminho do executável Microsoft Edge.

    Returns:
        Caminho absoluto do PDF gerado.

    Raises:
        FileNotFoundError: Se o Markdown não existir.
        ValueError: Se a saída tentar substituir o arquivo de entrada.
        RuntimeError: Se a geração ou estabilização do sumário falhar.
        OSError: Se arquivos temporários ou a saída não puderem ser gravados.
    """
    markdown_path = markdown_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    edge_path = edge_path.expanduser().resolve()

    if not markdown_path.is_file():
        raise FileNotFoundError(f"Arquivo Markdown não encontrado: {markdown_path}")
    if markdown_path == output_path:
        raise ValueError("O arquivo de saída não pode substituir o Markdown.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_text = markdown_path.read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(
        prefix="markdown-pdf-",
        dir=output_path.parent,
    ) as temporary_directory:
        temporary_path = Path(temporary_directory)
        html_path = temporary_path / "document.html"
        page_numbers: dict[str, int] = {}
        for render_number in range(1, 4):
            html, headings = markdown_to_html(
                markdown_text,
                markdown_path.parent.as_uri() + "/",
                page_numbers,
            )
            html_path.write_text(html, encoding="utf-8")
            temporary_pdf = temporary_path / f"render-{render_number}.pdf"
            profile_path = temporary_path / f"edge-profile-{render_number}"
            render_html_to_pdf(
                html_path,
                temporary_pdf,
                edge_path,
                profile_path,
            )

            updated_page_numbers = extract_page_numbers(temporary_pdf, headings)
            if updated_page_numbers == page_numbers:
                temporary_pdf.replace(output_path)
                return output_path
            page_numbers = updated_page_numbers

        raise RuntimeError(
            "A paginação do sumário não estabilizou após três renderizações."
        )


def main(argv: list[str] | None = None) -> int:
    """Processa argumentos da CLI e gera o PDF solicitado.

    Args:
        argv: Argumentos opcionais; ``None`` usa os argumentos do processo.

    Returns:
        Código de saída zero em caso de sucesso e um em caso de erro.
    """
    parser = argparse.ArgumentParser(
        description="Converte um arquivo Markdown em PDF A4 usando o Edge."
    )
    parser.add_argument("markdown_file", type=Path, help="Arquivo Markdown de entrada.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="PDF de saída (padrão: mesmo nome do Markdown com extensão .pdf).",
    )
    parser.add_argument(
        "--edge",
        help="Caminho do msedge.exe, caso o Edge não esteja no local padrão.",
    )
    args = parser.parse_args(argv)

    markdown_path = args.markdown_file.expanduser().resolve()
    output_path = args.output or markdown_path.with_suffix(".pdf")

    try:
        result = generate_pdf(
            markdown_path,
            output_path,
            find_edge(args.edge),
        )
    except (
        OSError,
        RuntimeError,
        ValueError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    print(f"PDF gerado: {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
