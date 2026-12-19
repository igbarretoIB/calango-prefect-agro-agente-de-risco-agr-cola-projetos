# PyMdown Extensions

## O que é e para que serve

PyMdown Extensions acrescenta recursos de formatação ao Python-Markdown e
ao MkDocs. O projeto usa detalhes expansíveis e blocos de código avançados.

## Funcionalidades

`pymdownx.details` habilita blocos expansíveis; `pymdownx.superfences`
permite cercas personalizadas, inclusive diagramas Mermaid.
`pymdownx.tabbed` organiza conteúdo em abas e `pymdownx.inlinehilite` permite
realce em trechos de código inline, caso estejam habilitados no arquivo de
configuração. As extensões são ativadas explicitamente e a ordem de parsing
pode influenciar o resultado.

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

Exemplo de bloco expansível pronto para inserir em uma página Markdown:

```text
??? example "Ver cálculo"
    A produtividade estimada usa os indicadores disponíveis e as regras
    documentadas; não representa garantia de rendimento.
```

O bloco funciona somente quando `pymdownx.details` está habilitada e a
indentação do conteúdo está correta.

## Extensões e saída

| Extensão | Efeito |
|---|---|
| `admonition` | Converte blocos de aviso, nota e alerta em painéis temáticos. |
| `pymdownx.details` | Cria blocos expansíveis a partir de `???`. |
| `pymdownx.superfences` | Processa blocos de código e cercas customizadas. |
| Fence `mermaid` | Passa o conteúdo Mermaid ao mecanismo de renderização do site. |
| `pymdownx.tabbed` | Pode organizar conteúdo em abas se habilitada. |

O bloco didático `??? note` é apresentado como uma seção recolhida com o
título “Detalhes”; clicar no título mostra o texto indentado. A cerca
Mermaid só vira diagrama se a configuração e o JavaScript correspondente
estiverem disponíveis no site.

## Exemplo de aviso, detalhes e saída

```markdown
!!! warning "Limitação"
    A referência é estadual e histórica; não é uma previsão municipal.

??? info "Como interpretar"
    Abra este bloco para consultar a explicação adicional.
```

Com `admonition` e `pymdownx.details` habilitadas, o primeiro bloco vira um
aviso destacado e o segundo uma seção recolhida/expansível. A renderização é
feita pelo site MkDocs; sem essas extensões, a sintaxe permanece texto comum.
`superfences` também processa cercas Mermaid e blocos de código sem
interferir na execução de Python.

## Abas, teclas e cercas customizadas

`pymdownx.tabbed` organiza conteúdo em abas; `pymdownx.keys` estiliza
atalhos de teclado; `pymdownx.superfences` processa cercas de código e
configurações personalizadas como Mermaid. Cada extensão precisa ser ativada
no YAML. Uma cerca `mermaid` depende ainda do JavaScript responsável por
renderizar o diagrama.

```yaml
markdown_extensions:
  - pymdownx.tabbed:
      alternate_style: true
  - pymdownx.keys
  - pymdownx.superfences
```

No Markdown, cabeçalhos e conteúdo indentado formam abas quando `tabbed` está
habilitada; `++ctrl+alt+m++` é renderizado como atalho visual pelo `keys`.
Sem a extensão correspondente, a sintaxe permanece texto.

### Detalhes, avisos e diagramas

```markdown
!!! tip "Leitura"
    Confira a unidade antes de comparar os valores.

??? example "Abrir diagrama"
    ```mermaid
    flowchart LR
      Dados --> Callback --> Grafico
    ```
```

`admonition` renderiza o aviso, `pymdownx.details` cria conteúdo expansível,
e `superfences` encaminha Mermaid ao renderizador. A falta de JavaScript
Mermaid pode deixar o código visível sem converter o diagrama; isso não
impede a leitura do texto alternativo.

## Referência ampliada das principais APIs: referência prática por biblioteca

## PyMdown Extensions: visão de API

Adiciona sintaxe Markdown avançada.

Detalhes usam `???`; advertências usam `!!!`; superfences processa cercas customizadas. Mermaid precisa de JavaScript e pode depender de rede.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O site usa detalhes, superfences Mermaid e extensões de avisos.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `pymdownx.details` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pymdownx.superfences` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pymdownx.tabbed` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pymdownx.keys` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pymdownx.inlinehilite` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `custom_fences` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `mermaid` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `alternate_style` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `admonition` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `collapse` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `emoji` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `highlight` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
print("??? note + pymdownx.details")

```

Saída esperada:

```text
??? note + pymdownx.details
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

print(version("pymdown-extensions"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
