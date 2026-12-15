# PyMdown Extensions

## O que é e para que serve

PyMdown Extensions acrescenta recursos de formatação ao Python-Markdown e
ao MkDocs. O projeto usa detalhes expansíveis e blocos de código avançados.

## Funcionalidades

`pymdownx.details` habilita blocos expansíveis; `pymdownx.superfences`
permite cercas personalizadas, inclusive diagramas Mermaid.

## Exemplo didático

Em um arquivo Markdown, com as extensões configuradas:

```text
??? note "Detalhes"
    Este conteúdo pode ser expandido.
```

A indentação associa o conteúdo ao bloco. A aparência depende do tema.

## No projeto

Trecho de `docs/mkdocs.yml`:

```yaml
- pymdownx.details
- pymdownx.superfences:
    custom_fences:
      - name: mermaid
        class: mermaid
        format: !!python/name:pymdownx.superfences.fence_code_format
```

Mermaid também depende do JavaScript configurado pelo site; seu carregamento
externo pode exigir rede. Confira o build antes de publicar alterações.
