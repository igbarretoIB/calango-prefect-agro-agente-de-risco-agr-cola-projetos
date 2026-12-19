# Branca

## O que é e para que serve

Branca fornece elementos de HTML e templates usados por Folium. No projeto,
ela permite acrescentar mensagens e comportamento JavaScript ao mapa.

## Funcionalidades

`Element` adiciona conteúdo HTML; `MacroElement` e `Template` permitem gerar
scripts ligados ao ciclo de renderização do mapa.
`get_root()` acessa a raiz do documento e seus slots `header`, `html` e
`script`. Um `MacroElement` recebe um template Jinja e é incorporado ao mapa
quando a árvore de elementos é renderizada.

## Exemplo didático

```python
import folium
from branca.element import Element

mapa = folium.Map(location=[-19.92, -43.94], tiles=None)
mapa.get_root().html.add_child(Element("<p>Mapa ilustrativo</p>"))
print("Mapa ilustrativo" in mapa.get_root().render())
```

O HTML do exemplo é constante. Não insira texto não confiável sem tratamento.

## No projeto

Trecho de `dashboard/app.py`, dentro de `mapa_nasa_html`:

```python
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
  document.body.appendChild(aviso);
}});
{{% endmacro %}}
"""
)
mapa.add_child(aviso)
```

`MacroElement` integra o template ao mapa. O bloco Jinja insere no documento o
nome JavaScript da camada; o listener `tileerror` cria um aviso se o provedor
falhar. `mapa.add_child` incorpora o comportamento ao HTML final. Textos de
município são escapados antes de entrar no popup.

Forma geral de inserir um elemento criado pelo aplicativo:

```python
from branca.element import Element

mapa.get_root().html.add_child(Element("<p>Conteúdo estático</p>"))
```

Esse exemplo só é seguro porque o HTML é constante. Para texto externo,
converta valores em texto escapado antes de interpolá-los; `Element` não
sanitiza HTML ou JavaScript.

## APIs principais e resultado renderizado

| API | Efeito |
|---|---|
| `Element(html)` | Adiciona conteúdo HTML estático a um slot do documento. |
| `MacroElement()` | Cria um nó que participa do ciclo de renderização do Folium. |
| `Template(texto)` | Define o fragmento Jinja de HTML/JavaScript do nó. |
| `mapa.add_child(elemento)` | Anexa o nó à árvore do mapa. |
| `mapa.get_root().render()` | Serializa a árvore como documento HTML. |

No exemplo didático acima, a expressão impressa retorna:

```text
True
```

Isso confirma apenas que o fragmento está no HTML renderizado; não verifica
se o JavaScript ou as imagens remotas foram executados pelo navegador.

## Colormaps para valores contínuos

`branca.colormap.LinearColormap` cria uma escala contínua de cores; `StepColormap`
classifica valores em faixas. O método `colormap(valor)` devolve uma cor CSS e
`to_step(...)` converte uma escala contínua em intervalos. `caption` fornece
um rótulo para a legenda.

```python
from branca.colormap import LinearColormap

escala = LinearColormap(
    colors=["#fff7bc", "#fec44f", "#d95f0e"],
    vmin=0,
    vmax=100,
    caption="Precipitação (mm)",
)
print(escala(0), escala(100), escala.caption)
```

**Resultado esperado:** a primeira cor é o amarelo claro, a última é o
laranja escuro e a legenda recebe `Precipitação (mm)`. Os valores são
normalizados entre `vmin` e `vmax`; converta dados ausentes e valores fora da
faixa de forma explícita antes de associá-los às feições.

```python
escala_por_faixa = escala.to_step(index=[0, 10, 30, 60, 100])
print(escala_por_faixa(20))
```

O retorno é uma string de cor no formato CSS. A divisão de classes é
determinística e útil para representar faixas de chuva ou risco, mas a
interpretação agronômica dos limites deve vir da regra de negócio, não da
paleta visual.

## Elementos HTML e extensões Folium

`Figure` é a raiz de um documento; seus slots `header`, `html` e `script`
recebem recursos, marcação e JavaScript. `Element` é apropriado para markup
estático. `MacroElement` mais `Template` é indicado quando o conteúdo precisa
referenciar o nome JavaScript de outro elemento durante a renderização
(como o listener `tileerror` no painel).

```python
from branca.element import Figure, Html

figura = Figure(width="100%", height="400px")
figura.html.add_child(Html("<p>Mapa incorporado</p>"))
documento = figura.render()
print("<p>Mapa incorporado</p>" in documento)
print(figura.get_name())
```

**Saída:** `True` e o nome gerado da figura (`Figure...`). O identificador
gerado pode variar por instância; não o fixe em testes. `Html` e `Element`
inserem conteúdo HTML sem sanitização: escape dados fornecidos por usuários
antes de interpolá-los. A Branca ajuda a montar o documento, mas não valida
conteúdo nem executa o JavaScript.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Branca: visão de API

Fornece elementos HTML, templates Jinja e escalas de cor usadas pelo Folium.

O HTML do mapa é montado como uma árvore. `MacroElement` usa um template Jinja para adicionar JavaScript ligado à renderização. Colormap transforma um número em uma cor CSS.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O aviso de falha dos tiles NASA usa `MacroElement` e `Template` em `dashboard/app.py`.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Element` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Html` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Figure` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `MacroElement` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Template` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `LinearColormap` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `StepColormap` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_step` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_name` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `add_child` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `render` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from branca.colormap import LinearColormap
scale = LinearColormap(["#ffffb2","#fd8d3c","#bd0026"], vmin=0, vmax=100)
print(scale(0), scale(100), scale.caption)

```

Saída esperada:

```text
#ffffb2 #bd0026 None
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

print(version("branca"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
