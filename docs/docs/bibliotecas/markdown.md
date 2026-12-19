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

## Extensões e saída

| API/Extensão | Efeito |
|---|---|
| `markdown.markdown(texto)` | Converte Markdown em uma string HTML. |
| `tables` | Converte tabelas Markdown em elementos `<table>`. |
| `fenced_code` | Converte blocos de código cercados por fences. |
| `sane_lists` | Interpreta listas com regras previsíveis. |
| `escape(texto, quote=False)` | Trata texto como texto antes da conversão, não como HTML ativo. |
| `Extension` / `Treeprocessor` | Permitem adicionar transformação ao pipeline do Markdown. |

Para o exemplo didático, a saída é:

```html
<p><strong>Chuva:</strong> 10 mm</p>
```

O escaping e a extensão de segurança do relatório fazem parte do tratamento
de conteúdo não confiável; conversão Markdown sozinha não é sanitização.

## Conversão de tabela e lista

```python
import markdown

fonte = "| Indicador | Valor |\n|---|---|\n| Chuva | 10 mm |"
resultado = markdown.markdown(fonte, extensions=["tables", "sane_lists"])
print(resultado)
```

```html
<table>
<thead>
<tr>
<th>Indicador</th>
<th>Valor</th>
</tr>
</thead>
<tbody>
<tr>
<td>Chuva</td>
<td>10 mm</td>
</tr>
</tbody>
</table>
```

O conversor pode habilitar extensões por chamada ou por instância `Markdown`.
`Extension` registra processadores; `Treeprocessor` percorre a árvore já
convertida e é o ponto usado pela política do relatório para ajustar links e
imagens. Não insira diretamente HTML gerado a partir de texto de usuário.

## Instância de conversor e extensões

`markdown.Markdown(extensions=[...])` mantém uma instância reutilizável e
`convert(texto)` realiza conversões; `reset()` limpa o estado entre
documentos. Extensões como `tables`, `fenced_code`, `toc` e `sane_lists`
adicionam recursos. `markdown.markdown(...)` é uma conveniência para uma
conversão simples. A saída é uma string HTML e ainda requer política de
sanitização quando o conteúdo é controlado por usuário.

```python
import markdown

conversor = markdown.Markdown(extensions=["tables", "fenced_code", "toc"])
html = conversor.convert(
    "# Chuva\n\n| Dia | mm |\n|---|---:|\n| Hoje | 4 |"
)
print("<table>" in html, 'id="chuva"' in html)
```

```text
True True
```

`toc` gera âncoras de título e `tables` cria tabela HTML. Se reutilizar a
instância em documentos diferentes, chame `reset()` para reiniciar o estado
da tabela de conteúdos.

### Renderizar elementos e manter segurança

O pipeline converte Markdown para uma árvore de elementos e só então aplica
extensões. `Extension` registra configurações/processadores e `Treeprocessor`
altera a árvore; o projeto usa extensão própria para remover construções
inadequadas no PDF. Escape e sanitização são problemas diferentes: escape
impede interpretação de HTML no texto, enquanto sanitização controla tags,
atributos e URLs permitidos.

```python
from html import escape
import markdown

texto_usuario = '<img src=x onerror="alert(1)">'
seguro_como_texto = markdown.markdown(escape(texto_usuario, quote=False))
print("<img" in seguro_como_texto, "&lt;img" in seguro_como_texto)
```

```text
False True
```

O resultado exibe a entrada como texto em vez de criar um elemento `<img>`.
No relatório, mantenha o escaping e a extensão de segurança juntos; não
desative-os para obter formatação adicional sem revisão.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Python-Markdown: visão de API

Converte Markdown em HTML com extensões.

Markdown não sanitiza HTML por si só. `Markdown` mantém estado/links, `convert()` retorna HTML e `reset()` prepara novo documento.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `dashboard/relatorio.py` escapa a análise e usa tabelas/listas com uma extensão de segurança própria.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `markdown` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Markdown` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `convert` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `reset` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Extension` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Treeprocessor` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BlockProcessor` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `InlineProcessor` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `tables` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fenced_code` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `toc` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `sane_lists` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `escape` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import markdown
html=markdown.markdown("|Dia|mm|
|---|---:|
|Hoje|4|",extensions=["tables"])
print("<table>" in html)

```

Saída esperada:

```text
True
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

print(version("python-markdown"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
