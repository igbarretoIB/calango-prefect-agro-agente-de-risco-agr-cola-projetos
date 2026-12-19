# JavaScript dos diagramas Mermaid

## Visão geral

A documentação usa Markdown, PyMdown Superfences e Mermaid para renderizar
diagramas de arquitetura e fluxo. O código Python transforma as cercas
` ```mermaid ` no elemento `.mermaid`; o JavaScript do projeto então aplica
tema, controles de zoom e seleção de pipelines.

Os arquivos envolvidos são:

| Arquivo | Responsabilidade |
|---|---|
| `docs/mkdocs.yml` | Declara o bloco Mermaid, o script externo e os recursos JavaScript/CSS. |
| `docs/docs/javascripts/mermaid-init.js` | Inicializa o Mermaid e monta controles interativos nos SVGs. |
| `docs/docs/stylesheets/puc-minas.css` | Aplica a paleta Calango Agro à barra, botão, SVG e seleção. |
| `docs/docs/bibliotecas/pymdown-extensions.md` | Documenta a extensão que reconhece cercas customizadas. |

O conteúdo é renderizado no navegador. Nenhum pipeline ou diagrama existente
é convertido em servidor para uma imagem estática.

## Configuração no MkDocs

O bloco do tema declara Mermaid como cerca customizada:

```yaml
markdown_extensions:
  - pymdownx.superfences:
      custom_fences:
        - name: mermaid
          class: mermaid
          format: !!python/name:pymdownx.superfences.fence_code_format

extra_javascript:
  - https://unpkg.com/mermaid@11/dist/mermaid.min.js
  - javascripts/mermaid-init.js

extra_css:
  - stylesheets/puc-minas.css
```

`name: mermaid` identifica o tipo da cerca. `class: mermaid` coloca a classe
esperada pelo JavaScript. `extra_javascript` carrega o Mermaid e o inicializador
na ordem configurada. `extra_css` fornece as regras Calango Agro.

Uma cerca Mermaid é escrita assim:

````markdown
```mermaid
flowchart LR
  Usuario --> Painel
  Painel --> API
  API --> Agente
```
````

A saída esperada é um SVG interativo contendo três etapas e suas conexões.
Se o JavaScript não estiver disponível, o navegador pode continuar exibindo
o código-fonte ou um estado de carregamento; o conteúdo não deve ser
considerado renderizado apenas por estar escrito no Markdown.

## Inicialização do Mermaid

`mermaid-init.js` usa um ESM do Mermaid 11 e evita processar o mesmo diagrama
mais de uma vez:

```javascript
mermaidPromise ||= import(mermaidUrl).then((module) => {
  module.default.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    theme: "base",
    themeVariables,
  });
  return module.default;
});
```

`startOnLoad: false` impede uma inicialização automática antes de o MkDocs
substituir todos os blocos. `securityLevel: "strict"` reduz comportamentos
HTML/JavaScript não autorizado dentro do diagrama. `theme: "base"` permite
configurar explicitamente cores e fonte.

O objeto `themeVariables` usa a identidade visual do projeto:

```javascript
const themeVariables = {
  primaryColor: "#eef9ed",
  primaryTextColor: "#09291a",
  primaryBorderColor: "#08752a",
  secondaryColor: "#f6faf6",
  tertiaryColor: "#ffffff",
  lineColor: "#39815c",
  textColor: "#09291a",
  clusterBkg: "#f8fbf8",
  clusterBorder: "#39815c",
  edgeLabelBackground: "#ffffff",
  fontFamily: '"Segoe UI", Arial, sans-serif',
};
```

Os significados principais são:

| Variável | Uso |
|---|---|
| `primaryColor` | Fundo dos nós principais. |
| `primaryTextColor` | Texto dentro dos nós. |
| `primaryBorderColor` | Contorno dos nós. |
| `secondaryColor` | Estados secundários e superfícies claras. |
| `lineColor` | Linhas e conexões. |
| `clusterBkg` | Fundo de grupos/subpipelines. |
| `clusterBorder` | Contorno de grupos/subpipelines. |
| `edgeLabelBackground` | Fundo dos textos das conexões. |
| `fontFamily` | Fonte visual alinhada ao tema. |

## Preparação dos blocos

O bloco original é preparado antes da renderização:

```javascript
const code = diagram.querySelector("code");
const container = document.createElement("div");
container.className = diagram.className;
container.dataset.mermaidStarted = "true";
```

O script preserva quebras `<br>` e transforma o texto em nós de texto dentro
do container. Depois registra `data-mermaid-started` para evitar reprocessar
o mesmo diagrama em alterações do DOM.

Quando PyMdown cria novos blocos após uma navegação instantânea ou atualização
de página, o `MutationObserver` detecta a mudança:

```javascript
const observer = new MutationObserver(() => {
  void renderPendingDiagrams();
});
observer.observe(document.documentElement, {
  childList: true,
  subtree: true,
});
```

Esse observador acompanha novos elementos `.mermaid` adicionados ao documento.
No `DOMContentLoaded`, o script tenta novamente:

```javascript
document.addEventListener("DOMContentLoaded", () => {
  void renderPendingDiagrams();
});
```

O efeito é que o diagrama seja renderizado tanto no carregamento inicial
quanto em mudanças dinâmicas.

## Transformação em SVG interativo

Depois de `mermaid.run`, o script recebe o elemento SVG e chama
`makeDiagramInteractive(diagram)`:

```javascript
await mermaid.run({ nodes: diagrams });
diagrams.forEach(makeDiagramInteractive);
```

A função:

1. localiza `diagram.querySelector("svg")`;
2. calcula o `viewBox` inicial;
3. cria uma barra de ferramentas;
4. identifica nós e clusters;
5. registra zoom, arrasto, seleção e teclado;
6. marca o diagrama como processado.

Um `WeakSet` impede que o mesmo diagrama receba controles duplicados:

```javascript
const interactiveDiagrams = new WeakSet();

if (interactiveDiagrams.has(diagram)) return;
interactiveDiagrams.add(diagram);
```

A vantagem é preservar os listeners durante atualizações parciais do DOM.

## Barra de controles

A barra criada pelo JavaScript contém:

- seletor de pipeline/bloco;
- botão diminuir zoom `−`;
- botão aumentar zoom `+`;
- botão restaurar `↺`.

Ela é criada como `div` com papel ARIA `toolbar`:

```javascript
const toolbar = document.createElement("div");
toolbar.className = "calango-mermaid-toolbar";
toolbar.setAttribute("role", "toolbar");
toolbar.setAttribute(
  "aria-label",
  "Controles do diagrama Mermaid",
);
```

A implementação não usa botões HTML presentes no Markdown: cria controles
após o SVG ser gerado pelo Mermaid.

## Seleção de pipelines e nós

O script procura nós `.node` e grupos `.cluster` dentro do SVG:

```javascript
const nodes = Array.from(
  svg.querySelectorAll(".node, .cluster"),
);
```

Para cada elemento, procura o texto visível:

```javascript
const label = node.querySelector(".nodeLabel, .cluster-label")
  || node.querySelector("text");
const text = (label?.textContent || "").trim();
```

O texto vira uma opção do seletor:

```javascript
const option = document.createElement("option");
option.value = String(index);
option.textContent = text;
selector.append(option);
```

Ao escolher uma opção:

1. o destaque anterior é removido;
2. o elemento selecionado recebe `.calango-mermaid-selected`;
3. `getBBox()` obtém a região do nó ou cluster;
4. o `viewBox` recebe padding;
5. o SVG aproxima o elemento selecionado.

```javascript
node.classList.add("calango-mermaid-selected");
const box = node.getBBox();
const padding = Math.max(box.width, box.height) * 0.25;

applyViewBox({
  x: box.x - padding,
  y: box.y - padding,
  width: box.width + padding * 2,
  height: box.height + padding * 2,
});
```

Exemplo de opção:

```text
Todos os pipelines
Coleta climática
Processamento Prefect
Geração do PDF
```

As opções reais dependem dos textos dos nós ou clusters presentes no SVG.
Selecionar `Todos os pipelines` chama o ajuste inicial e remove o destaque.

Os nós também podem ser selecionados por clique ou teclado:

```javascript
node.setAttribute("tabindex", "0");
node.setAttribute("role", "button");

node.addEventListener("click", () => {
  selector.value = node.dataset.calangoMermaidIndex;
  selector.dispatchEvent(new Event("change"));
});

node.addEventListener("keydown", (event) => {
  if (event.key !== "Enter" && event.key !== " ") return;
  event.preventDefault();
  node.dispatchEvent(new Event("click"));
});
```

O elemento recebe um índice, pode ser focado pelo Tab e pode ser ativado
com Enter ou Espaço.

## Zoom por botão

`zoom(factor, anchor)` altera o `viewBox` do SVG. A largura e altura são
limitadas entre um décimo e oito vezes o tamanho inicial:

```javascript
const width = Math.min(
  initialViewBox.width * 8,
  Math.max(
    initialViewBox.width / 8,
    currentViewBox.width * factor,
  ),
);
const height = width * (heightRatio);
```

A implementação mantém o ponto de referência durante a aproximação:

```javascript
applyViewBox({
  x: anchor.x - (anchor.x - currentViewBox.x) * scaleX,
  y: anchor.y - (anchor.y - currentViewBox.y) * scaleY,
  width,
  height,
});
```

Os botões usam `zoomStep = 1.25`:

- zoom in usa `1 / zoomStep`;
- zoom out usa `zoomStep`;
- reset aplica o `viewBox` inicial.

Saída visual:

```text
SVG aproximado, recortando ou centralizando a região
SVG afastado até o limite mínimo definido
Estado inicial restaurado pelo botão ↺
```

## Zoom pelo mouse e touch

O evento `wheel` altera o zoom com base no ponteiro:

```javascript
svg.addEventListener("wheel", (event) => {
  event.preventDefault();
  zoom(
    Math.exp(event.deltaY * 0.002),
    pointAt(event),
  );
}, { passive: false });
```

`pointAt(event)` converte a posição da tela em coordenada SVG por meio de
`getScreenCTM()` e `inverse()`.

Arrasto usa `PointerEvent`:

```javascript
svg.addEventListener("pointerdown", (event) => {
  svg.setPointerCapture(event.pointerId);
  drag = {
    pointerId: event.pointerId,
    x: event.clientX,
    y: event.clientY,
    viewBox: { ...currentViewBox },
  };
});
```

Durante `pointermove`, o script converte deslocamento em pixels para deslocamento
na unidade do `viewBox` e reaplica a posição:

```javascript
x: drag.viewBox.x -
  ((event.clientX - drag.x) / bounds.width) *
  drag.viewBox.width
```

O cursor muda para `grab` e `grabbing`. Duplo clique também restaura o
`viewBox` inicial.

## Estilo Calango Agro

A interface usa regras em `puc-minas.css`:

```css
.calango-mermaid-interactive {
  border: 1px solid #dce8df;
  border-radius: 12px;
  background: #ffffff;
  box-shadow: 0 8px 24px rgba(6, 21, 13, .06);
}

.calango-mermaid-toolbar {
  background: #f6faf6;
  border-bottom: 1px solid #dce8df;
}

.calango-mermaid-toolbar button,
.calango-mermaid-selector {
  color: #09291a;
  background: #ffffff;
  border: 1px solid #bfd1c4;
}
```

O nó selecionado usa verde escuro e um contorno amarelo-verde:

```css
.calango-mermaid-selected rect,
.calango-mermaid-selected polygon,
.calango-mermaid-selected path,
.calango-mermaid-selected circle {
  stroke: #08752a !important;
  stroke-width: 3px !important;
  filter: drop-shadow(
    0 0 5px rgba(163, 217, 46, .8)
  );
}
```

Estados de foco usam `#a3d92e`, mantendo contraste com o verde institucional.

Em telas menores que 600 px, o seletor ocupa toda a largura e a barra pode
quebrar em duas linhas:

```css
@media (max-width: 600px) {
  .calango-mermaid-toolbar {
    flex-wrap: wrap;
  }

  .calango-mermaid-selector {
    width: 100%;
  }
}
```

## Fluxo completo de execução

```text
MkDocs recebe o Markdown
  -> PyMdown identifica a cerca mermaid
  -> mermaid-init prepara o código
  -> Mermaid gera o SVG
  -> MutationObserver detecta o novo elemento
  -> makeDiagramInteractive cria controles
  -> usuário seleciona pipeline ou arrasta/aproxima
  -> viewBox do SVG é atualizado
  -> CSS Calango Agro estiliza controles e seleção
```

## Diagnóstico e erros

O script registra falhas de importação ou renderização:

```javascript
console.error(
  "Não foi possível renderizar os diagramas Mermaid.",
  error,
);
```

Problemas comuns:

| Sintoma | Causa provável | Verificação |
|---|---|---|
| Código permanece textual | Superfence não configurada ou CDN indisponível | Conferir `pymdownx.superfences` e rede |
| SVG sem toolbar | Script não carregado ou erro no Mermaid | Abrir console do navegador |
| Seletor vazio | Nó não possui texto ou usa outro elemento | Inspecionar classes `.node` e `.cluster` |
| Zoom não reage | SVG não possui `viewBox` válido | Conferir atributo gerado pelo Mermaid |
| Cores antigas | Cache CSS ou arquivo antigo no container | Reconstruir docs e atualizar com Ctrl+F5 |
| Seleção não destaca | Elemento não contém formas retângulo/polígono/círculo | Expandir a regra CSS no tipo específico |

## Referência dos arquivos

- Configuração: `docs/mkdocs.yml`
- Inicialização: [mermaid-init.js](javascripts/mermaid-init.js)
- Estilo: [puc-minas.css](stylesheets/puc-minas.css)
- Extensão Mermaid: [PyMdown Extensions](bibliotecas/pymdown-extensions.md)
