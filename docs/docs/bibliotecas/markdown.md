# Python-Markdown

## O que é e para que serve

O pacote `Markdown` converte texto Markdown em HTML. No projeto formata a
análise do agente no relatório PDF; também integra o site de documentação.

## Funcionalidades

`markdown.markdown` aceita extensões como `tables` e `fenced_code`.
Conversão Markdown, por si só, não é sanitização de conteúdo não confiável.

## Exemplo didático

```python
import markdown
from html import escape

texto = "**Chuva:** 10 mm"
html = markdown.markdown(escape(texto, quote=False))
print(html)  # <p><strong>Chuva:</strong> 10 mm</p>
```

O texto é fictício. Para conteúdo não confiável é necessário também controlar
atributos e URLs; escapar HTML sozinho não resolve todos os riscos.

## No projeto

Trecho de `dashboard/relatorio.py`:

```python
return markdown.markdown(
    escape(analise, quote=False),
    extensions=["tables", "fenced_code", "sane_lists", _ExtensaoSeguranca()],
)
```

A extensão própria transforma imagens em texto e remove links considerados
inseguros; consulte a implementação antes de reutilizar essa política de
segurança em outro contexto.
