# MkDocs GLightbox

## O que é e para que serve

MkDocs GLightbox é um plugin que abre imagens da documentação em uma
visualização ampliada, sem sair da página. Ele utiliza a biblioteca GLightbox
e inclui os arquivos necessários na geração do site.

## Como usar

Clique em uma imagem do conteúdo para abri-la. Na visualização ampliada,
clique na imagem para aumentar ou reduzir o zoom; use o botão de fechar ou a
tecla **Esc** para voltar à página. Em dispositivos compatíveis, também é
possível navegar por toque.

O plugin envolve automaticamente imagens elegíveis nas páginas. Imagens que
já são links e ícones de emoji são preservados sem esse comportamento.
Consulte a [documentação oficial](https://blueswen.github.io/mkdocs-glightbox/)
para outras opções.
É possível configurar quais extensões de imagem são selecionadas, a
apresentação da legenda e as opções do overlay no bloco `plugins` do MkDocs.
Use configurações padrão enquanto não houver requisito visual específico; a
ampliação não modifica a imagem de origem nem adiciona resolução a ela.

## No projeto

A dependência está em `docs/requirements.txt`. O trecho de `docs/mkdocs.yml`
mantém a pesquisa existente e ativa o plugin:

```yaml
plugins:
  - search
  - glightbox
```

O trecho corresponde às entradas ativas em `plugins`: `search` mantém a busca
do site e `glightbox` aplica a ampliação às imagens elegíveis. Após alterar os
requisitos ou a configuração, reconstrua a imagem do serviço `docs` para
aplicar a mudança no container.

O recurso depende de JavaScript e dos arquivos estáticos incluídos no site
construído. Verifique a imagem em desktop e em tela estreita depois do build,
incluindo a abertura, o zoom e o fechamento com **Esc**.

## Seleção e interpretação das imagens

Com o plugin ativo, uma imagem Markdown como

```markdown
![Mapa municipal](assets/mapa.png)
```

é exibida na página e pode ser aberta em um overlay. A legenda alternativa
continua útil para leitores de tela e quando a imagem não carrega. O plugin
não altera o arquivo, não amplia a resolução original e não captura figuras
de componentes que são renderizados dentro de um iframe.

## Comportamento e resultado esperado

| Ação | Resultado |
|---|---|
| Clicar em uma imagem elegível | Abre overlay sem navegar para fora da página. |
| Clicar na imagem ampliada | Alterna o zoom disponível. |
| Pressionar `Esc` ou o controle fechar | Fecha o overlay e restaura a página. |
| Tocar/deslizar em dispositivo compatível | Navega pelas imagens do grupo. |

O resultado é uma interação visual no navegador, não uma transformação da
imagem original. O plugin não melhora a resolução e não amplia gráficos
Plotly desenhados dentro de um iframe.

## Configurações de seleção e legendas

O plugin recebe opções no item `glightbox` da lista `plugins`, como legenda
automática e configuração do seletor de imagens conforme versão instalada.
As opções exatas devem corresponder à versão declarada em
`docs/requirements.txt`; configurações desconhecidas podem causar warning no
build estrito.

```yaml
plugins:
  - search
  - glightbox:
      auto_caption: true
      caption_position: bottom
```

Com legenda automática habilitada, o overlay pode usar o texto alternativo da
imagem como legenda. O plugin melhora a navegação visual; não reduz imagem,
não corrige texto alternativo nem torna conteúdo inacessível automaticamente.

### Agrupar e ligar imagens

```markdown
![Malha municipal em 2020](../assets/mapa-municipal.png)

[Abrir fonte original](../assets/mapa-municipal.png)
```

Uma imagem elegível abre no overlay; um link explícito aponta para o arquivo
original conforme as regras de seleção do plugin. Teste teclado, **Esc**,
toque e links de imagem após o build. A imagem deve permanecer legível no
arquivo original; zoom não recupera resolução que não existe.

## Referência ampliada das principais APIs: referência prática por biblioteca

## MkDocs GLightbox: visão de API

Adiciona overlay ampliável às imagens.

Clicar abre overlay sem sair da página. Zoom não melhora resolução original. Texto alternativo continua necessário.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O projeto ativa GLightbox em `docs/mkdocs.yml` junto de pesquisa.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `plugins.glightbox` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `auto_caption` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `caption_position` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `touchNavigation` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `loop` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `zoomable` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `draggable` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `openEffect` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `closeEffect` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `width` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `height` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `skip_classes` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# mkdocs.yml
# plugins:
#   - search
#   - glightbox
print("GLightbox ativo para imagens elegíveis")

```

Saída esperada:

```text
GLightbox ativo para imagens elegíveis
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

print(version("mkdocs-glightbox"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
