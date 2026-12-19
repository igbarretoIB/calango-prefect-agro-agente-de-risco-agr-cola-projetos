# MkDocs Material

## O que é e para que serve

MkDocs Material é um tema para sites MkDocs. Fornece navegação, pesquisa,
realce de código e componentes visuais da documentação do Calango.

## Funcionalidades

A configuração `theme` seleciona o tema e recursos como abas de navegação,
pesquisa e botão de cópia dos blocos de código.
O tema pode ser configurado para idioma, logo, paleta, navegação e avisos.
Essas opções mudam apresentação e navegação do site; o conteúdo e os links
continuam definidos nos arquivos Markdown e na navegação do MkDocs.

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
  features:
    - navigation.tabs
    - navigation.sections
    - navigation.expand
    - navigation.top
    - search.suggest
    - search.highlight
    - content.code.copy
```

Esse bloco é a configuração efetiva: idioma e logo identificam o site; os
recursos habilitam abas, navegação expandida, retorno ao topo, sugestões e
destaque de busca e cópia de código. A versão suportada para o container está
em `docs/requirements.txt`.

## Opções principais e resultado

| Configuração | Efeito visível |
|---|---|
| `language` / `logo` | Localiza os rótulos e identifica o site. |
| `navigation.tabs` | Separa grupos principais em abas. |
| `navigation.sections` / `navigation.expand` | Organiza e expande a árvore lateral. |
| `navigation.top` | Mostra um controle de retorno ao topo. |
| `search.suggest` / `search.highlight` | Sugere resultados e destaca termos pesquisados. |
| `content.code.copy` | Adiciona botão de cópia aos blocos de código. |

O exemplo de configuração não produz saída no terminal: essas opções
alteram o HTML/CSS/JavaScript do site. O conteúdo textual e os exemplos
continuam sendo definidos pelos arquivos Markdown e referências de código.

## Tema e navegação configurados

```yaml
theme:
  name: material
  language: pt-BR
  palette:
    primary: green
    accent: amber
  features:
    - navigation.tabs
    - navigation.sections
    - search.suggest
    - content.code.copy
```

`theme.name` seleciona o pacote instalado; `language` escolhe rótulos
localizados; `palette` configura cores e `features` ativa comportamentos da
interface. **Saída visual:** abas de navegação, seções laterais, sugestões
de busca e botão para copiar código. Nenhuma dessas opções modifica o Python
documentado.

## Paleta, componentes e conteúdo

`theme.palette` define cores e pode configurar alternância claro/escuro;
`features` ativa comportamentos da navegação e busca. O tema oferece
admonitions integradas ao Python-Markdown e classes visuais próprias, mas a
sintaxe dos componentes depende também das extensões configuradas. A
documentação de componentes do Material detalha opções e versões.

```yaml
theme:
  name: material
  palette:
    - scheme: default
      primary: green
      toggle:
        icon: material/brightness-7
        name: Ativar modo escuro
    - scheme: slate
      primary: green
      toggle:
        icon: material/brightness-4
        name: Ativar modo claro
```

No site, o seletor alterna a paleta entre padrão e escura e persiste a
preferência no navegador. A configuração muda apresentação, não o conteúdo,
permissões ou segurança da página.

### Blocos de aviso e navegação

Com suporte a admonition habilitado, `!!! note`, `!!! warning` e
`!!! tip` criam avisos. Recursos como `navigation.tabs`, `navigation.sections`,
`navigation.expand`, `search.suggest` e `content.code.copy` controlam a
estrutura principal do site.

```markdown
!!! warning "Interpretação"
    A referência estadual não é uma previsão garantida para cada município.
```

O tema renderiza um painel de aviso com título e conteúdo indentado. Se a
extensão `admonition` não estiver ativa, a marcação não se transforma no
componente esperado.

## Referência ampliada das principais APIs: referência prática por biblioteca

## MkDocs Material: visão de API

Tema responsivo e navegação para MkDocs.

O tema muda navegação e apresentação; não muda o Markdown ou Python. Recursos devem ser suportados pela versão instalada.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O projeto usa abas, seções expandidas, busca, topo e botão copiar.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `theme.name` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `language` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `logo` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `palette` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `scheme` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `primary` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `accent` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `navigation.tabs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `navigation.sections` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `navigation.expand` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `navigation.top` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `search.suggest` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `search.highlight` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `content.code.copy` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
theme={"name":"material","language":"pt-BR"}
print(theme["name"],theme["language"])

```

Saída esperada:

```text
material pt-BR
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

print(version("mkdocs-material"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
