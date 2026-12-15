# MkDocs Material

## O que é e para que serve

MkDocs Material é um tema para sites MkDocs. Fornece navegação, pesquisa,
realce de código e componentes visuais da documentação do Calango.

## Funcionalidades

A configuração `theme` seleciona o tema e recursos como abas de navegação,
pesquisa e botão de cópia dos blocos de código.

## Exemplo didático

```yaml
theme:
  name: material
  language: pt-BR
  features:
    - navigation.tabs
    - content.code.copy
```

Use esse trecho em `mkdocs.yml` de um projeto com o tema instalado; não
representa uma instalação automática.

## No projeto

Trecho de `docs/mkdocs.yml`:

```yaml
theme:
  name: material
  language: pt-BR
  logo: assets/logo_calango_agro.png
```

O arquivo também habilita navegação expandida e pesquisa. A versão suportada
para o container está em `docs/requirements.txt`.
