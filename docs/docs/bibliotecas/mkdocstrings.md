# mkdocstrings

## O que é e para que serve

mkdocstrings é um plugin MkDocs que gera referências a partir de docstrings,
assinaturas e código-fonte. O handler Python do projeto segue estilo Google.

## Funcionalidades

Uma diretiva `::: modulo.objeto` insere documentação automaticamente.
Opções do handler controlam caminhos de importação, membros e exibição do código.

## Exemplo didático

Em uma página Markdown de um projeto configurado:

```text
::: meu_pacote.meu_modulo.minha_funcao
```

O objeto precisa existir no caminho de busca do handler. Esse texto é uma
diretiva de documentação, não um comando de terminal.

## No projeto

Trecho de `docs/mkdocs.yml`:

```yaml
options:
  docstring_style: google
  filters:
    - "!^__"
  members: true
  members_order: source
```

O resultado pode ser consultado em [Código e docstrings](../codigo.md).
Uma docstring inadequada pode produzir aviso e impedir o build estrito.
