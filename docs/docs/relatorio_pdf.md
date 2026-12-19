# Geração do relatório PDF agroclimático

Este capítulo descreve a geração do relatório técnico a partir da seleção
feita no painel Calango Agro. O documento é produzido sob demanda: o Dash
valida e prepara um recorte dos dados, o Prefect coordena as etapas, o agente
redige uma análise textual e Playwright/Chromium imprime o HTML em PDF.

O relatório combina análise gerada por IA, tabelas montadas pelo Python e
figuras Plotly. A análise não substitui laudo, diagnóstico agronômico nem
decisão de seguro. Os limites financeiros usados pelo painel são simulados.

> **Ponto importante sobre a origem dos dados:** o agente não lê a tela do
> navegador, não consulta o banco SQLite nem chama a API meteorológica para
> este relatório. Ele recebe o `contexto` que o callback Dash já carregou e
> preparou para a cidade e cultura selecionadas.

Esta página descreve o fluxo inteiro. Para a referência independente da
montagem HTML, tabelas, código-fonte e impressão, consulte
[Construção HTML e PDF](construcao_pdf.md).

## 1. Fluxo completo

```mermaid
flowchart TD
    Browser["Pessoa usuária<br/>Gerar relatório PDF"] --> Callback["Dash: baixar_relatorio"]
    Callback --> Validate["Validar token, filtros,<br/>cadastro e configuração"]
    Validate --> Snapshot["Snapshot + apólice<br/>e figuras Plotly"]
    Snapshot --> Memory["Dicionário temporário<br/>no processo do painel"]
    Memory --> Flow["Flow Prefect<br/>gerar-relatorio-agroclimatico"]
    Flow --> Recover["Task recuperar_dados"]
    Recover --> AgentTask["Task redigir_analise"]
    AgentTask --> Agent["LangChain Agent + Groq<br/>contexto já selecionado"]
    Agent --> Analysis["Texto em Markdown"]
    Analysis --> PdfTask["Task gerar_documento"]
    Snapshot --> PdfTask
    PdfTask --> HTML["montar_html<br/>tabelas + figuras + estilos"]
    HTML --> BrowserEngine["Playwright + Chromium"]
    BrowserEngine --> Bytes["Bytes PDF em memória"]
    Bytes --> Download["dcc.Download<br/>relatorio-calango-agro.pdf"]
    Flow --> Cleanup["finally: remover snapshot temporário"]
```

O painel chama o flow diretamente no processo Dash; não é necessário
deployment nem worker Prefect para esta ação. A API do Prefect precisa estar
configurada para acompanhar a execução. O snapshot e as figuras ficam em
memória enquanto o flow roda; `executar_fluxo` os remove no bloco `finally`,
inclusive quando uma etapa falha. O PDF final também é devolvido em memória,
não gravado como arquivo permanente pelo servidor.

## 2. Como os dados saem do Dash

### 2.1 O callback que prepara o recorte

O callback `atualizar` consulta o clima para as coordenadas do município,
combina a resposta da API com as referências e os rendimentos do SQLite e
monta `contexto`. Em seguida, cria também o snapshot que será usado pelo
relatório:

```python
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
```

O callback entrega o conteúdo da página, o contexto corrente e uma versão
assinada do snapshot:

```python
return conteudo, contexto, assinador.dumps(snapshot)
```

Os três valores atualizam, na ordem, `dados.children`, `contexto.data` e
`contexto-relatorio.data`. O objeto usado no navegador é assinado pelo
`URLSafeSerializer`: a assinatura permite detectar alterações, mas **não
criptografa** nem torna o conteúdo confidencial.

O `contexto` contém, entre outros campos:

| Chave | Informação usada no relatório |
|---|---|
| `municipio`, `codigo_ibge`, `uf`, `cultura` | Identidade do recorte selecionado. |
| `clima` | Condições atuais, histórico diário e previsão da API meteorológica. |
| `dia_comparado` | Último dia completo do histórico usado na comparação. |
| `referencia_estadual` | Referências climáticas da UF para temperatura e precipitação. |
| `produtividade_anual` | Rendimento estadual por ano para a cultura selecionada. |
| `produtividade_media_estadual` | Média simples dos valores positivos disponíveis. |
| `produtividade_anos_validos`, `produtividade_unidade` | Quantidade de anos válidos e unidade. |
| `metodologia` | Resumo do método e das limitações dos indicadores. |

O snapshot acrescenta horário de captura, coordenadas cadastradas e
descrições legíveis das condições meteorológicas. Quando o usuário clica em
“Gerar relatório PDF”, o callback busca novamente a apólice no SQLite e
acrescenta `snapshot["apolice"]`. As figuras são reconstruídas com os mesmos
dados climáticos e estaduais do contexto.

### 2.2 Validações antes de chamar o agente

`baixar_relatorio` não aceita um recorte antigo só porque existe um token:

1. exige o token e valida sua assinatura;
2. compara UF, município e cultura do snapshot com os filtros atuais;
3. confirma que município, cultura e apólice continuam cadastrados;
4. verifica `GROQ_API_KEY` ou `GROQ_API` e `PREFECT_API_URL`;
5. cria as figuras e inicia `executar_fluxo`.

Trecho do callback que verifica se o token corresponde à seleção:

```python
snapshot = assinador.loads(token)
contexto = snapshot["contexto"]
if (
    contexto["codigo_ibge"] != codigo
    or contexto["cultura"] != cultura
    or contexto["uf"] != uf
):
    return no_update, "Aguarde a atualização da cidade e cultura selecionadas."
```

O `no_update` preserva o estado atual do download e só a mensagem de status
é atualizada. Se a validação passa, as quatro figuras são construídas na
ordem que o HTML espera:

```python
figuras = [
    grafico_mapa(
        snapshot["latitude"], snapshot["longitude"], contexto["municipio"]
    ),
    grafico_clima(clima),
    grafico_vento(clima),
    grafico_produtividade(contexto["produtividade_anual"]),
]
pdf = executar_fluxo(snapshot, figuras)
```

No PDF, o mapa usa as coordenadas do ponto representativo cadastrado. A
visualização do mapa no painel é outra chamada: usa centroide e limite
municipal. A figura do PDF não recebe o polígono municipal.

## 3. Como o Prefect transporta os dados

### 3.1 Snapshot temporário no mesmo processo

`executar_fluxo` requer `PREFECT_API_URL`, gera um identificador UUID aleatório
e guarda o par `(snapshot, figuras)` em `_snapshots`, protegido por um `Lock`.
O flow recebe o identificador, não o dicionário inteiro:

```python
identificador = uuid4().hex
with _lock:
    _snapshots[identificador] = (snapshot, figuras)
try:
    return fluxo_relatorio(identificador)
finally:
    with _lock:
        del _snapshots[identificador]
```

A task `recuperar_dados` lê esse par do dicionário em memória. Este detalhe
explica por que o flow é executado localmente pelo painel: executar essas
tasks em outro processo ou worker não compartilharia o dicionário e o
identificador não teria os dados correspondentes.

### 3.2 Flow e tasks

O flow chama as tasks em sequência e passa a saída de cada etapa para a
seguinte:

```python
@flow(name="gerar-relatorio-agroclimatico", persist_result=False)
def fluxo_relatorio(identificador: str) -> bytes:
    snapshot, figuras = recuperar_dados(identificador)
    analise = redigir_analise(snapshot["contexto"])
    return gerar_documento(snapshot, analise, figuras)
```

| Etapa Prefect | Recebe | Produz |
|---|---|---|
| `recuperar-dados-do-painel` | UUID temporário. | Snapshot completo e quatro figuras. |
| `redigir-analise-do-agente` | Apenas `snapshot["contexto"]`. | Texto de análise do agente. |
| `gerar-pdf` | Snapshot, análise e figuras. | Bytes do PDF. |

Flow e tasks usam `persist_result=False`; as tasks usam também `NO_CACHE`.
Isso evita armazenar seus resultados como cache ou resultados persistidos do
Prefect, mas não significa que o Prefect deixe de registrar metadados da
execução.

## 4. Como o agente recebe e usa os dados

### 4.1 A entrada da task de análise

A task do relatório não busca novos dados. Ela passa a instrução e o
`contexto` recebido do flow para `agente.chat.responder`:

```python
def redigir_analise(contexto: dict) -> str:
    return responder(INSTRUCAO, contexto, origem="relatorio")
```

A instrução específica do relatório pede análise em português, limita a
resposta aos dados enviados e deixa tabelas e gráficos para a etapa de HTML:

```python
INSTRUCAO = (
    "Redija em português uma análise técnica de apoio estruturada para o relatório "
    "do município e cultura selecionados. Resuma as condições atuais e previsões, "
    "os desvios em relação às referências e a produtividade estadual. Explique as "
    "fontes e limitações. Use exclusivamente os dados fornecidos, sem inventar "
    "medições, limiares, diagnóstico, previsão municipal de produtividade ou "
    "conclusão de seguro. Identifique incertezas e recomende revisão por profissional. "
    "Não invente preços ou cotações, que não estão disponíveis no contexto. "
    "Não inclua tabelas nem gráficos; eles serão adicionados separadamente."
)
```

Além dessa instrução, o agente possui um prompt de sistema comum ao chat e ao
relatório. Ele orienta o modelo a usar o contexto selecionado, informar dados
ausentes, tratar produtividade como referência estadual histórica e não
inventar previsões municipais ou conclusões de seguro. Para precipitação,
explica que dividir a média mensal pelos dias do mês é uma aproximação, não
uma normal diária observada.

### 4.2 Ferramenta que entrega o contexto

`responder` serializa o dicionário como JSON, sem aceitar valores NaN ou
Infinitos. Cria uma ferramenta local que devolve exatamente esse JSON:

```python
def responder(pergunta, contexto, historico=None, *, origem="chat"):
    ...
    dados = json.dumps(contexto, ensure_ascii=False, allow_nan=False)

    @tool
    def consultar_dados_selecionados() -> str:
        """Retorna o clima e as referencias da cidade e cultura selecionadas."""
        return dados
```

Em seguida, constrói o agente LangChain com `ChatGroq`. O JSON também é
incluído no prompt de sistema como contexto disponível; a ferramenta
`consultar_dados_selecionados` oferece o mesmo recorte ao agente quando ele
precisa consultá-lo:

```python
model = ChatGroq(
    model=os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b",
    api_key=SecretStr(api_key),
    temperature=0,
    timeout=30,
    max_retries=1,
)
agent = create_agent(
    model=model,
    tools=[consultar_dados_selecionados],
    system_prompt=f"{SYSTEM}\nContexto disponivel: {dados}",
)
result = agent.invoke(
    {"messages": [{"role": "user", "content": question}]},
    config={"recursion_limit": 8, "run_name": "calango-agro-relatorio"},
)
```

`temperature=0` reduz variação, mas não garante respostas determinísticas nem
elimina erros factuais; por isso, o documento identifica a análise como
gerada por IA e recomenda revisão humana. `timeout=30` e `max_retries=1`
limitam a chamada ao provedor. `recursion_limit=8` limita os passos do agente.
Se a resposta vier vazia, a função lança erro e a geração não segue como se
tivesse sucesso.

**O que o agente não faz neste fluxo:** não consulta Open-Meteo, IBGE,
SQLite, arquivos locais, outras cidades ou preços. Também não recebe a
apólice nem as coordenadas. Um teste do projeto confirma que a task de análise
envia somente `snapshot["contexto"]`; a apólice só é usada pelo gerador do
documento na seção de risco simulado.

### 4.3 Saída textual e rastreamento

O agente retorna uma string Markdown. Ela é uma análise narrativa, não o
relatório inteiro; o código Python continua responsável pelas tabelas,
gráficos, valores numéricos e estrutura da página.

Se `LANGSMITH_TRACING=true`, a chamada recebe tags `calango-agro` e
`relatorio` e o nome de execução `calango-agro-relatorio`. Como o contexto é
usado pelo agente, o trace pode conter dados do contexto e a resposta gerada.
Sem a variável habilitada, o tracing LangSmith fica desligado. O Prefect
continua registrando sua própria execução e seus estados.

## 5. Como o HTML é estruturado

`montar_html(snapshot, analise, figuras)` transforma os três insumos em uma
página HTML completa. O resultado não depende de um template externo: a
função monta tabelas, incorpora a análise, serializa gráficos e devolve uma
string HTML com CSS e JavaScript.

### 5.1 Ordem das seções do documento

Antes das seções numeradas, o HTML apresenta o cabeçalho com logo incorporado,
título, município/UF, cultura, hora de geração e hora em que os dados foram
carregados. Logo depois, mostra o aviso de uso: a análise de IA requer revisão
e não é laudo, diagnóstico, previsão municipal de produtividade ou decisão de
seguro.

As seções numeradas do HTML são:

1. **Análise do agente**: conteúdo Markdown convertido para HTML.
2. **Condições e indicadores**: tabela de condições atuais, tabela de desvios
   do último dia completo e nota sobre a referência de produtividade.
3. **Alertas de risco simulados**: limites, status atual, valor demonstrativo,
   tabela de riscos diários e aviso de que limites e valores são fictícios.
4. **Previsão diária**: tabela dos dias da previsão, com condição, mín./máx.,
   média, chuva e vento máximo.
5. **Visualizações do painel**: mapa, clima/precipitação, vento e rendimento.
6. **Rendimento estadual por ano**: tabela dos valores anuais.
7. **Fontes e limitações**: Open-Meteo, referências históricas e IBGE.

Trecho real que ilustra o esqueleto de seções:

```html
<h2>1. Análise do agente</h2>
<div class="analise">...</div>
<h2>2. Condições e indicadores</h2>
...
<h2>3. Alertas de risco simulados</h2>
...
<h2>4. Previsão diária</h2>
...
<h2>5. Visualizações do painel</h2>
...
<h2>6. Rendimento estadual por ano</h2>
...
<h2>7. Fontes e limitações</h2>
```

Os números de títulos são títulos de seção dentro do conteúdo; o cabeçalho
principal do documento é “Relatório técnico agroclimático”.

### 5.2 Dados e tabelas

`_valor` formata números com uma casa decimal e unidade, ou devolve
“Indisponível” quando não há valor. `_tabela` recebe cabeçalhos e linhas,
escapa cada valor com `html.escape` e cria o HTML sem concatenar conteúdo
arbitrário como marcação:

```python
def _tabela(cabecalhos: list[str], linhas: list[list[Any]]) -> str:
    cabecalho = "".join(f"<th>{escape(str(item))}</th>" for item in cabecalhos)
    corpo = "".join(
        "<tr>" + "".join(f"<td>{escape(str(item))}</td>" for item in linha) + "</tr>"
        for linha in linhas
    )
    return f"<table><thead><tr>{cabecalho}</tr></thead><tbody>{corpo}</tbody></table>"
```

#### Tabela de condições atuais

O código prepara estes itens para a tabela “Informação / Valor”:

| Informação | Exemplo ilustrativo |
|---|---|
| Condição atual | Chuva |
| Temperatura atual | 25.0 °C |
| Umidade atual | 60.0 % |
| Vento atual | 7.0 km/h |
| Chuva prevista em 7 dias | 7.0 mm |
| Rendimento estadual médio | 3000.0 kg/ha |

#### Comparação climática

`desvio` compara o último dia histórico completo com as referências estaduais.
Temperatura usa °C; precipitação usa a aproximação em mm/dia. Por exemplo,
com observação de 24 °C e referência de 22 °C, e chuva de 1 mm/dia contra
referência de 3 mm/dia, o resultado ilustrativo é:

```text
Temperatura diária: 2.00 °C acima da referência (22.00 °C).
Precipitação diária: 2.00 mm/dia abaixo da referência (3.00 mm/dia).
```

Essa comparação não é uma previsão. A nota do relatório explicita que a
referência de chuva vem da média mensal dividida pelo número de dias do mês.

#### Alertas

A tabela de resumo contém limite máximo de temperatura, limite mínimo de
precipitação, classificação atual, valor segurado simulado e pior status com
fator demonstrativo. Uma segunda tabela apresenta, para cada dia previsto,
temperatura máxima e precipitação diária comparadas aos mesmos limites.
`avaliar_risco`, `classificar_temperatura` e `classificar_precipitacao` são
as mesmas regras demonstrativas usadas no painel, não uma avaliação
agronômica profissional.

Exemplo **fictício**, usando os valores do fixture de testes:

```text
Indicador                         Resultado
Temperatura atual                 25.0 °C — Normal
Chuva prevista em 7 dias          7.0 mm — Alerta
Pior status e indenização        Alerta — 10%: R$ 300.00

Data        Temperatura máxima prevista   Chuva diária prevista
01/02/2024  30.0 °C — Alerta               1.0 mm — Crítico
```

O relatório exibe junto da tabela que o valor segurado e os limites são
aleatórios para demonstração e não representam contrato ou pagamento.

#### Previsão e rendimento

A tabela da previsão usa os registros de `clima["daily_forecast"]` e as
descrições pareadas por `zip(..., strict=True)`. Se quantidade de dias e
descrições não coincidir, a montagem falha, em vez de omitir linhas. Exemplo
de uma linha sintética:

```text
Data        Condição  Mín.     Máx.     Média    Chuva   Vento máx.
01/02/2024  Chuva     18.0 °C  30.0 °C  24.0 °C  1.0 mm  20.0 km/h
```

A tabela final mostra ano e rendimento estadual da cultura. Não converte os
dados estaduais em produtividade municipal prevista.

### 5.3 Como a análise em Markdown vira conteúdo HTML

A resposta do modelo é tratada como conteúdo não confiável. Antes da conversão
Markdown, caracteres HTML são escapados; depois, uma extensão de segurança
remove imagens e restringe links:

```python
def _analise_html(analise: str) -> str:
    return markdown.markdown(
        escape(analise, quote=False),
        extensions=["tables", "fenced_code", "sane_lists", _ExtensaoSeguranca()],
    )
```

Consequências práticas:

- títulos, listas, tabelas Markdown e blocos de código podem ser formatados;
- HTML fornecido pelo agente não é executado como marcação ativa;
- imagens Markdown são convertidas em texto alternativo, sem carregar imagem;
- links só permanecem clicáveis se forem HTTP/HTTPS válidos; `javascript:`
  e outros esquemas são neutralizados.

Por exemplo, uma resposta Markdown ilustrativa:

```markdown
### Condições observadas

- **Temperatura:** consultar os indicadores do recorte.
- A referência é estadual e histórica.

| Indicador | Leitura |
|---|---|
| Chuva | Valor previsto |
```

aparece no documento como título, lista formatada e tabela; seus números e
afirmações concretas dependem do retorno real do modelo. O exemplo não é uma
resposta gravada nem um resultado garantido.

## 6. Como os gráficos são incorporados

O Dash já produz as quatro figuras Plotly. `montar_html` não recalcula suas
séries: converte cada figura para JSON e ajusta o tamanho para impressão:

```python
graficos = []
for figura in figuras:
    grafico = go.Figure(figura)
    grafico.update_layout(width=680, height=350, autosize=False)
    graficos.append(json.loads(grafico.to_json()))
graficos_json = json.dumps(graficos, ensure_ascii=True).replace("<", "\\u003c")
```

O HTML cria quatro contêineres e desenha-os pela ordem das figuras:

| Elemento | Índice | Conteúdo |
|---|---:|---|
| `grafico-0` | 0 | Mapa Plotly do município, centralizado nas coordenadas cadastradas. |
| `grafico-1` | 1 | Temperatura e precipitação histórica/prevista. |
| `grafico-2` | 2 | Vento máximo diário. |
| `grafico-3` | 3 | Rendimento estadual por ano. |

O código embute o JavaScript do Plotly no HTML, sem depender de CDN para a
biblioteca de gráficos:

```html
<script>{get_plotlyjs()}</script>
<script>
const figuras = ...;
Promise.all(figuras.map((figura, i) => Plotly.newPlot(
  `grafico-${i}`, figura.data, figura.layout, {staticPlot: true}
))).then(() => { window.relatorioPronto = true; })
  .catch((erro) => { window.relatorioErro = String(erro); });
</script>
```

`staticPlot: true` desativa interações próprias do navegador; o propósito é
imprimir figuras já renderizadas. O `replace("<", "\\u003c")` evita inserir
caracteres `<` como marcação executável dentro do bloco JavaScript.

O mapa do relatório usa OpenStreetMap como estilo do Plotly e depende de
carregar tiles externos para que a imagem do mapa seja impressa. O marcador
usa o ponto representativo cadastrado; não é a mesma geometria de centroide e
limite municipal mostrada na visualização interativa do painel.

## 7. Página HTML, CSS e quebras de página

O documento começa com `<!doctype html>`, define idioma `pt-br` e codificação
UTF-8. O logo é lido de `dashboard/assets/logo_calango_agro.png`, codificado
em Base64 e inserido como `data:image/png`; não depende de buscar o arquivo por
URL durante a impressão.

O CSS define papel A4 com margens de 15 mm, cores da identidade visual,
tipografia, cabeçalho, tabelas e regras para evitar divisões ruins:

```css
@page { size: A4; margin: 15mm; }
body { font: 10pt Arial, sans-serif; color: #17362a; line-height: 1.4; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; }
th, td { border: 1px solid #cbd9ce; padding: 5px; text-align: left; }
th { background: #e7f2e9; }
tr { break-inside: avoid; }
.aviso { background: #fff5dc; padding: 10px; border-left: 4px solid #d49b3a; }
.grafico { width: 680px; height: 350px; break-inside: avoid; }
```

`break-inside: avoid` tenta manter linhas e gráficos juntos na paginação.
Como o conteúdo é variável, a quantidade de páginas também pode variar.
O aviso usa cor e borda além do texto, e as tabelas continuam legíveis em
escala de impressão.

## 8. Conversão HTML → PDF pelo Playwright

`gerar_pdf` chama `montar_html`, inicia Chromium headless, cria uma página e
usa `page.set_content` para carregar o documento:

```python
page.set_content(html, wait_until="load", timeout=60000)
page.wait_for_function(
    "window.relatorioPronto || window.relatorioErro", timeout=60000
)
erro = page.evaluate("window.relatorioErro || null")
if erro:
    raise RuntimeError("Não foi possível renderizar os gráficos do relatório.")
```

O marcador `window.relatorioPronto` só é definido quando todos os gráficos
Plotly terminam de montar. Se qualquer gráfico falha, a exceção fica em
`window.relatorioErro`; o backend interrompe a geração em vez de produzir um
PDF com figuras vazias.

Depois, o código espera a rede ficar ociosa, verifica que ao menos um tile do
OpenStreetMap retornou HTTP 200 e imprime:

```python
return page.pdf(
    format="A4",
    print_background=True,
    prefer_css_page_size=True,
)
```

`print_background=True` mantém cores e fundos do CSS. O navegador roda com
aceleração de renderização configurada para ambiente headless. Um bloco
`finally` fecha o Chromium mesmo se a página, os gráficos ou o mapa falharem.

Falhas explícitas incluem:

- gráficos Plotly não renderizados;
- timeout enquanto o mapa carrega;
- nenhum tile OpenStreetMap com resposta HTTP 200;
- falha ao iniciar ou usar Chromium/Playwright.

Nesses casos, o flow falha e os bytes não são devolvidos como sucesso.

## 9. Download e mensagens de estado

Quando o flow devolve `bytes`, o callback entrega o conteúdo ao componente
`dcc.Download` com o nome `relatorio-calango-agro.pdf`:

```python
return dcc.send_bytes(pdf, "relatorio-calango-agro.pdf"), (
    "Relatório gerado. Revise a análise antes de utilizá-la."
)
```

O navegador inicia o download; o servidor não escreve o resultado num arquivo
persistente. Enquanto a tarefa roda, `running` marca
`relatorio-em-andamento` e o callback `disponibilidade` mantém o botão
desabilitado. Erros de validação, API Prefect, Groq, LangSmith, Playwright ou
dados incompletos atualizam `relatorio-status` com uma mensagem explícita.
Exemplos:

```text
Carregue os dados do município e da cultura antes de gerar.
Os dados do relatório expiraram ou são inválidos. Atualize o clima.
Configure GROQ_API_KEY ou GROQ_API para usar o agente.
Configure PREFECT_API_URL para gerar o relatório.
O navegador não conseguiu gerar o PDF. Consulte os logs.
```

## 10. Testes automatizados que demonstram a montagem

`dashboard/test_relatorio.py` usa snapshots sintéticos e quatro figuras
Plotly vazias para testar a montagem sem depender de consulta meteorológica
real ou de resposta ao vivo da Groq. Entre outros casos, os testes verificam:

- se município, data, rendimento e alertas estão no HTML;
- se análise Markdown é formatada, mas HTML ativo e links inseguros são
  neutralizados;
- se os quatro contêineres gráficos existem;
- se falta de temperatura máxima aparece como “Indisponível”;
- se Playwright imprime HTML, e `pypdf` encontra os textos esperados no PDF;
- se falha na etapa de análise interrompe o flow antes de tentar gerar PDF;
- se latitude, longitude e apólice não são enviadas ao agente;
- se o snapshot temporário é removido quando o flow falha.

Para executar somente esses testes:

```powershell
uv run pytest dashboard/test_relatorio.py -q
```

O teste que valida o PDF lê o texto extraído, o que verifica conteúdo e
estrutura textual, mas não substitui inspeção visual de paginação, cores e
quebras de página.

## 11. Resumo da responsabilidade de cada parte

| Parte | Responsabilidade |
|---|---|
| `dashboard/app.py` | Validar seleção, preparar snapshot e figuras, controlar download e status. |
| `dashboard/fluxo_relatorio.py` | Coordenar as tasks Prefect, invocar o agente e limpar os dados temporários. |
| `agente/chat.py` | Preparar o contexto JSON, criar ferramenta LangChain e solicitar a análise à Groq. |
| `dashboard/relatorio.py` | Montar tabelas e HTML seguro, incluir Plotly e imprimir em PDF. |
| Playwright/Chromium | Renderizar HTML/CSS/JavaScript e devolver bytes PDF. |
| `dashboard/test_relatorio.py` | Verificar conteúdo, tratamento seguro do Markdown, orquestração e PDF sintético. |

Para a construção da interface e a atualização dos gráficos, consulte
[Painel Calango Agro: construção e funcionamento com Dash](dashboard.md).
Para os conceitos gerais e outras tarefas Prefect, consulte
[Prefect: conceitos e módulos](prefect.md).

## 12. Referência dos módulos que implementam o PDF

Os blocos seguintes são extraídos dos módulos Python com `mkdocstrings`.
Além das assinaturas e docstrings, o site mostra o código-fonte conforme a
configuração `show_source: true`. Assim é possível seguir a função descrita
neste capítulo até sua implementação.

### `dashboard.fluxo_relatorio`

Este módulo contém a recuperação do snapshot, a chamada ao agente, a task de
geração do documento, o flow e a função que gerencia o armazenamento
temporário:

::: dashboard.fluxo_relatorio
    options:
      members:
        - recuperar_dados
        - redigir_analise
        - gerar_documento
        - fluxo_relatorio
        - executar_fluxo

### `dashboard.relatorio`

Este módulo valida os argumentos, monta as tabelas e o HTML completo e
controla a impressão por Chromium/Playwright:

::: dashboard.relatorio
    options:
      members:
        - montar_html
        - gerar_pdf

Para as demais funções do painel — inclusive `criar_app`, os helpers de
gráficos e a API climática — consulte
[Módulos Dash e PDF](codigo.md#modulos-dash-pdf).
