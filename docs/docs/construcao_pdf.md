# Construção do PDF: módulos `dashboard.relatorio` e `dashboard.fluxo_relatorio`

Esta referência foca o código que transforma o recorte selecionado no Dash
em HTML e depois em PDF. O fluxo completo de dados — inclusive snapshot,
agente, validações e estados do download — está em
[Geração detalhada do relatório PDF](relatorio_pdf.md).

## Separação de responsabilidades

| Módulo/função | Entrada | Saída e responsabilidade |
|---|---|---|
| `dashboard.fluxo_relatorio.recuperar_dados` | Identificador do snapshot temporário. | Recupera contexto e figuras produzidos pelo Dash. |
| `dashboard.fluxo_relatorio.redigir_analise` | Contexto selecionado. | Texto de análise do agente; não consulta outras cidades nem o banco. |
| `dashboard.relatorio.montar_html` | Snapshot, análise e figuras Plotly. | String HTML completa com tabelas, CSS e JavaScript dos gráficos. |
| `dashboard.relatorio.gerar_pdf` | Os mesmos dados e figuras. | Bytes do PDF A4 gerados por Chromium/Playwright. |

## Como o HTML é montado

`montar_html` formata valores, prepara tabelas e converte a análise Markdown.
Os dados de texto passam por escape HTML; a resposta do agente não é aceita
como marcação HTML ativa. As quatro figuras recebidas são serializadas para
JSON e incorporadas ao documento para renderização local com Plotly.

Exemplo reduzido de tabela com escape de valores:

```python
from html import escape


def tabela(cabecalhos, linhas):
    cabecalho = "".join(f"<th>{escape(str(item))}</th>" for item in cabecalhos)
    corpo = "".join(
        "<tr>" + "".join(f"<td>{escape(str(item))}</td>" for item in linha) + "</tr>"
        for linha in linhas
    )
    return f"<table><thead><tr>{cabecalho}</tr></thead><tbody>{corpo}</tbody></table>"

print(tabela(["Indicador"], [["Chuva"]]))
```

**Saída:**

```html
<table><thead><tr><th>Indicador</th></tr></thead><tbody><tr><td>Chuva</td></tr></tbody></table>
```

O documento contém cabeçalho, análise, indicadores, desvios, alertas
simulados, previsão, gráficos, rendimento estadual e fontes/limitações. Os
dados de risco e indenização são demonstrativos, não apólices nem previsões
de produtividade municipal.

## Como o HTML vira PDF

O Playwright carrega o HTML em Chromium headless, espera os gráficos
Plotly sinalizarem que terminaram de renderizar e solicita impressão em
papel A4:

```python
pdf = page.pdf(
    format="A4",
    print_background=True,
    prefer_css_page_size=True,
)
```

**Saída:** objeto `bytes` cujo conteúdo é um arquivo PDF (começa com a
assinatura `%PDF-`). Se o JavaScript dos gráficos falhar ou a renderização
expirar, a geração termina com erro em vez de devolver um PDF incompleto.

O CSS define margens de impressão, cabeçalhos, cores, tabelas e regras para
evitar dividir linhas e gráficos entre páginas. Como a previsão e a análise
variam por seleção, o número de páginas também pode variar.

## Dados que entram no documento

O callback do Dash envia o snapshot validado pelo token, a análise de texto
e as quatro figuras já construídas no painel. O HTML não consulta novamente
a API nem o SQLite:

```python
contexto = snapshot["contexto"]
clima = contexto["clima"]
apolice = snapshot["apolice"]
dia_comparado = contexto["dia_comparado"]
referencia_estadual = contexto["referencia_estadual"]
unidade = contexto["produtividade_unidade"]
```

O contexto carrega a cidade/cultura selecionadas, condições, histórico,
previsão e referências estaduais. O snapshot inclui ainda os limites e
valores fictícios usados pela simulação de seguro e descrições dos dias.
`figuras` mantém a ordem esperada pelo HTML:

| Índice | Figura | Conteúdo |
|---:|---|---|
| 0 | Mapa | Coordenadas do município e marcador do ponto cadastrado. |
| 1 | Clima | Temperatura e precipitação observadas/previstas. |
| 2 | Vento | Série diária de velocidade máxima. |
| 3 | Produtividade | Valores estaduais anuais da cultura selecionada. |

`montar_html` exige análise não vazia e exatamente quatro figuras. Se a
entrada não cumprir o contrato, levanta `ValueError` em vez de montar um
arquivo sem seções/gráficos.

## Ordem do relatório e conteúdo das tabelas

O HTML final agrupa os elementos nesta ordem:

1. Cabeçalho: logo em Base64, município/UF, cultura e carimbos de data/hora.
2. Aviso: finalidade demonstrativa e necessidade de revisão humana.
3. Análise do agente convertida de Markdown.
4. Condições atuais e comparação com referências estaduais.
5. Alertas de risco simulados, limites e valores ilustrativos.
6. Previsão diária com condição, temperaturas, chuva e vento.
7. Mapa, gráfico de clima, gráfico de vento e produtividade estadual.
8. Tabela anual de rendimento, fontes e limitações.

`_valor` formata número com uma casa decimal e unidade, ou a string
`Indisponível` para valor nulo. `_tabela` escapa cabeçalhos e células antes
de montar o `<table>`; por exemplo:

```python
print(_valor(None, "mm"))
print(_valor(2.5, "mm"))
```

```text
Indisponível
2.5 mm
```

A tabela de previsão usa `zip(..., strict=True)`: quantidade desigual de dias
e descrições é erro detectável, não truncamento silencioso. Os desvios de
temperatura/chuva são comparações históricas/estaduais, não previsão de
produtividade municipal.

## Markdown do agente e segurança do HTML

A análise é conteúdo não confiável. O código escapa HTML bruto antes da
conversão e usa a extensão própria para restringir links/imagens:

```python
analise = "### Condições\\n\\n- **Chuva:** 3 mm"
html_analise = markdown.markdown(
    escape(analise, quote=False),
    extensions=["tables", "fenced_code", "sane_lists", _ExtensaoSeguranca()],
)
```

**Saída:** HTML com `<h3>Condições</h3>` e uma lista com o texto em negrito.
HTML/script incluído na resposta do modelo é escapado; imagens não carregam
como marcação ativa e links fora dos esquemas permitidos são removidos ou
neutralizados. A conversão Markdown sozinha não é sanitização.

## Figuras Plotly dentro do HTML

Cada figura é copiada para uma figura serializável, recebe dimensões de
impressão e é convertida em JSON:

```python
graficos = []
for figura in figuras:
    grafico = go.Figure(figura)
    grafico.update_layout(width=680, height=350, autosize=False)
    graficos.append(json.loads(grafico.to_json()))
```

O HTML embute o JavaScript de Plotly com `get_plotlyjs()` e chama
`Plotly.newPlot` para cada `grafico-0` a `grafico-3`. O documento define
`window.relatorioPronto` somente após todos os gráficos terminarem; se algum
falhar, define `window.relatorioErro`. `staticPlot=True` desativa interações
que não são necessárias na impressão. O mapa Plotly pode buscar tiles
OpenStreetMap; a camada Folium/NASA do painel não é reutilizada como um
gráfico Plotly.

## CSS, impressão e falhas

O CSS define `@page` A4, margens, cores, cabeçalhos, tabelas e regras
`break-inside: avoid` para reduzir divisões ruins. O logo é incorporado ao
HTML, não buscado por URL. O número de páginas é variável porque a análise,
previsão e tabelas mudam para cada seleção.

| Falha | Comportamento |
|---|---|
| Análise vazia ou número de figuras diferente de quatro | `montar_html` levanta `ValueError`. |
| Plotly não sinaliza término ou reporta erro JavaScript | O backend lança erro; não envia PDF com gráficos vazios. |
| Chromium/Playwright não inicia | O flow falha e o callback apresenta erro. |
| Tiles externos não carregam no limite de tempo | A impressão é interrompida em vez de produzir mapa sem validação. |
| Teste não encontra texto no PDF | `pypdf` faz a asserção falhar. |

O navegador é fechado em `finally`, inclusive em falha. Em sucesso,
`gerar_pdf` devolve `bytes`; o callback Dash usa `dcc.send_bytes` com o nome
`relatorio-calango-agro.pdf`. No teste, `PdfReader(BytesIO(pdf))` extrai
texto e verifica se títulos/tabelas foram impressos; isso não substitui a
inspeção visual de gráficos, cores e quebras de página.

## Código-fonte dos módulos

As diretivas abaixo mostram as implementações extraídas diretamente do
projeto, incluindo a montagem de HTML, a impressão e a orquestração Prefect:

::: dashboard.relatorio
    options:
      members:
        - _analise_html
        - _valor
        - _tabela
        - montar_html
        - gerar_pdf

::: dashboard.fluxo_relatorio
    options:
      members:
        - recuperar_dados
        - redigir_analise
        - gerar_documento
        - fluxo_relatorio
        - executar_fluxo
