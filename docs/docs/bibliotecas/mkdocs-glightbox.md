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

## No projeto

A dependência está em `docs/requirements.txt`. O trecho de `docs/mkdocs.yml`
mantém a pesquisa existente e ativa o plugin:

```yaml
plugins:
  - search
  - glightbox
  - mkdocstrings:
      # Configuração das docstrings do projeto.
```

Após alterar os requisitos ou a configuração, reconstrua a imagem do serviço
`docs` para aplicar a mudança no container.
