# dash-iconify

## O que é e para que serve

`dash-iconify` disponibiliza ícones Iconify como componentes Dash. No projeto,
os ícones acompanham textos e não substituem nomes acessíveis dos controles.

## Funcionalidades

`DashIconify` recebe o identificador do ícone e sua largura; pode ser
combinado com elementos `html` e atributos de acessibilidade.
O identificador segue o formato `coleção:nome`. Ícones devem reforçar, não
substituir, o texto de botões e rótulos.

## Exemplo didático

```python
from dash import html
from dash_iconify import DashIconify

botao = html.Button([DashIconify(icon="solar:refresh-bold", width=20), "Atualizar"])
```

O ícone é visual; o texto identifica a ação para quem utiliza leitores de tela.
Para exibi-lo, inclua `botao` em um layout Dash.

## No projeto

Trecho de `dashboard/app.py`:

```python
return html.Span(
    DashIconify(icon=f"{ICONE}{nome}", width=tamanho),
    className="ui-icon",
    **{"aria-hidden": "true"},
)
```

`ICONE` é o prefixo `solar:`; o wrapper oculta o desenho decorativo da árvore
de acessibilidade, enquanto o texto do controle permanece disponível.
O helper `icone(nome, tamanho)` centraliza esse padrão para ações, cartões e
estados do painel. `DashIconify` constrói o componente visual, `className`
aplica o estilo compartilhado e `aria-hidden` evita que leitores de tela
anunciem o ícone como conteúdo redundante. Exemplo de composição:

```python
html.Button([icone("refresh-bold"), "Atualizar clima"], id="atualizar")
```

O nome após o prefixo precisa existir na coleção de ícones utilizada.

## Propriedades e resultado

| Propriedade | Uso |
|---|---|
| `icon` | Identificador `coleção:nome`, como `solar:refresh-bold`. |
| `width` / `height` | Tamanho do desenho SVG. |
| `color` / `style` | Cor e estilo visual, quando o ícone selecionado suporta a propriedade. |
| `className` | Classe CSS compartilhada com os estilos do Dash. |
| `aria-hidden` | Oculta ícones decorativos para evitar leitura redundante. |

O exemplo do botão renderiza um ícone de atualização seguido do texto
“Atualizar”. A saída é visual dentro da árvore de componentes Dash; sem um
servidor Dash e um navegador não há imagem PNG ou texto de terminal a
imprimir. No projeto, o `span` usa a classe `ui-icon`, enquanto o rótulo do
controle continua sendo texto acessível.

## Propriedades visuais e composição

`DashIconify` recebe `icon` no formato `prefixo:nome`. As propriedades mais
usadas são `width`, `height`, `color`, `rotate`, `flip`, `inline`, `style` e
`className`. `rotate` transforma a orientação; `flip` pode espelhar horizontal
ou verticalmente; `inline=True` alinha o SVG com texto corrente. A coleção e
o nome devem corresponder a um ícone válido no catálogo Iconify.

```python
from dash import html
from dash_iconify import DashIconify

linha = html.P([
    DashIconify(
        icon="mdi:weather-sunny",
        width="1.25em",
        color="#d58b00",
        inline=True,
        **{"aria-hidden": "true"},
    ),
    " Temperatura ensolarada",
])
```

**Resultado renderizado:** um sol âmbar alinhado à linha de texto; leitores
de tela anunciam o texto, não repetem o ícone decorativo. O componente gera
SVG no navegador, não uma imagem local em disco.

### Ícone como controle acessível

Para ações, coloque o ícone dentro de um botão com rótulo visível ou
`aria-label`. Não associe a semântica da ação somente à forma do desenho.
Dash continua responsável pelo evento de clique; `dash-iconify` só fornece a
representação visual.

```python
from dash import html
from dash_iconify import DashIconify

atualizar = html.Button(
    [
        DashIconify(icon="solar:refresh-bold", width=18, **{"aria-hidden": "true"}),
        html.Span("Atualizar dados"),
    ],
    id="atualizar",
    type="button",
)
print(atualizar.id, atualizar.type)
```

**Saída:** `atualizar button`. Em um callback, use
`Input("atualizar", "n_clicks")` para reagir ao clique. O uso de um texto
explícito mantém a ação identificável sem depender do SVG.

### Depuração e limitações

O componente pode ser inspecionado antes de renderizar por
`DashIconify(...).to_plotly_json()`, que retorna a estrutura serializável do
componente Dash: `type`, `namespace` e `props`. O navegador precisa carregar
o componente e resolver o identificador do ícone; verifique o console e a
coleção quando surgir um ícone vazio. `width` e `height` aceitam unidades CSS,
e cores são aplicadas como propriedade visual, não como classificação de
risco. Esta biblioteca não fornece gráficos, mapas nem callbacks.

## Referência ampliada das principais APIs: referência prática por biblioteca

## dash-iconify: visão de API

Renderiza ícones Iconify como componentes Dash.

O identificador usa `colecao:nome`. O desenho deve ser decorativo quando o texto do botão já identifica a ação. SVG é resolvido pelo navegador; nome ou coleção inexistente não cria uma ação.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O helper `icone()` adiciona o prefixo `solar:` e oculta o desenho da árvore acessível.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `DashIconify` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `icon` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `width` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `height` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `color` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `rotate` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `flip` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `inline` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `style` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `className` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `aria-hidden` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_plotly_json` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from dash_iconify import DashIconify
icon = DashIconify(icon="solar:refresh-bold", width=18,
                   **{"aria-hidden":"true"})
print(icon.icon, icon.width)

```

Saída esperada:

```text
solar:refresh-bold 18
```

## Composição recomendada

- Instancie o objeto principal antes de chamar operações dependentes.
- Use parâmetros explícitos e tipos válidos.
- Para rede, configure timeout e exceções específicas.
- Para arquivos, feche recursos em `finally` ou gerenciadores de contexto.
- Para dados externos, valide o schema mesmo com status HTTP positivo.
- Para dados sensíveis, evite logar credenciais, payload integral ou segredo.

## Erros comuns e diagnóstico

| Sintoma | Causa provável | Verificação |
|---|---|---|
| Objeto vazio ou `None` | Falha de configuração, arquivo, CRS ou entrada ausente | Validar entrada antes da chamada |
| Exceção de conexão | Serviço/host/navegador indisponível | Configurar timeout e transporte local |
| Resultado incompatível | Mudança de versão ou schema externo | Conferir lockfile e contrato |
| Erro ocorre sem efeito visível | Callback ou processo não propagou estado | Registrar fase e limpar estado antigo |
| Resultado parecer correto mas não ser válido | Cobertura não prova semântica nem precisão | Executar assertion e teste de limite |

## Versão instalada

```python
from importlib.metadata import version

print(version("dash-iconify"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
