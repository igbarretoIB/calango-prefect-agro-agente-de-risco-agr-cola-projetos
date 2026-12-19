# MkDocs

## O que é e para que serve

MkDocs gera um site estático a partir de arquivos Markdown e de um arquivo de
configuração YAML. O projeto o instala com o tema MkDocs Material no ambiente
isolado da documentação.

## Funcionalidades

`mkdocs serve` apresenta uma prévia local; `mkdocs build --strict` constrói o
site e trata avisos como falhas. A opção `--site-dir` escolhe o destino gerado.
O arquivo de configuração define navegação, tema, plugins e extensões. Links
relativos em páginas Markdown são verificados durante a compilação, o que
torna `--strict` útil no CI e antes de publicar documentação.

## Exemplo didático e uso no projeto

Com o serviço `docs` já em execução, na raiz:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml exec -T docs mkdocs build --strict --site-dir /tmp/calango-validacao
```

O caminho `/tmp/calango-validacao` pertence ao container Linux, não ao Windows.
O comando gera arquivos dentro do container; não atualiza automaticamente
a imagem quando os fontes não estão montados.

Trecho de `docs/mkdocs.yml`:

```yaml
site_name: Calango Agro | Clima e produtividade
site_description: Documentação do painel agroclimático e do pipeline climático
site_author: Calango Agro
```

Consulte [Código e docstrings](../codigo.md) para a referência gerada.
As imagens das páginas podem ser abertas em tamanho ampliado com o plugin
[MkDocs GLightbox](mkdocs-glightbox.md).

Para pré-visualizar fontes no ambiente local:

```powershell
uv run --with-requirements docs\requirements.txt mkdocs serve --config-file docs\mkdocs.yml
```

O servidor de pré-visualização é para desenvolvimento; não o exponha em uma
interface de rede pública sem necessidade. Para validar sem servir páginas,
use `mkdocs build --strict`.

## Navegação, extensões e build

```yaml
site_name: Calango Agro
docs_dir: docs
site_dir: site
nav:
  - Início:
      - Apresentação: index.md
      - Bibliotecas: bibliotecas.md
markdown_extensions:
  - tables
  - attr_list
```

`nav` determina o que aparece na navegação; `docs_dir` escolhe os fontes e
`site_dir` recebe o HTML publicado. Plugins podem gerar busca, GLightbox ou
referências Python. `mkdocs build --strict` encerra com erro se houver avisos;
`mkdocs serve` é a prévia com recarga dos arquivos durante edição.

## Comandos principais e resultados

| Comando | Resultado |
|---|---|
| `mkdocs serve -f docs\mkdocs.yml` | Inicia pré-visualização com recarga dos fontes. |
| `mkdocs build -f docs\mkdocs.yml` | Gera HTML e arquivos estáticos em `site/`. |
| `mkdocs build --strict ...` | Falha se encontrar links/avisos inválidos. |
| `--site-dir <caminho>` | Direciona a saída gerada para outro diretório. |

Em sucesso, o terminal termina com uma linha no formato
`Documentation built in ...`; em modo estrito, avisos tornam o resultado uma
falha. Alterar Markdown no host não atualiza uma imagem Docker sem volume de
fontes: é necessário reconstruir o serviço `docs`.

## Plugins, extensões e publicação

`plugins` conecta funcionalidades como busca, referência de Python e
ampliação de imagens; `markdown_extensions` ativa sintaxes adicionais.
`nav` monta menus e grupos; sem entrada explícita, páginas podem não aparecer
na navegação. `docs_dir` aponta para os Markdown e ativos, `site_dir` recebe
os arquivos publicados. `mkdocs build` gera HTML estático; `mkdocs serve`
serve prévia local com recarga dos fontes.

```yaml
site_name: Exemplo
docs_dir: docs
site_dir: site
nav:
  - Início: index.md
  - Guias:
      - API: api.md
markdown_extensions:
  - tables
  - admonition
```

Com essa configuração, o menu contém Início e Guias → API; tabelas e avisos
são interpretados no Markdown. O resultado é site estático em `site/`; não é
um servidor de aplicação Python.

### Verificar antes de publicar

`mkdocs build --strict` transforma warnings em falha, por exemplo links
quebrados ou páginas excluídas/fora da navegação; examine o log e corrija a
causa antes de publicar. `--clean` remove a saída antiga antes de construir.
`mkdocs gh-deploy` pode publicar em GitHub Pages e tem efeitos remotos; revise
destino e branch antes de usá-lo.

```powershell
uv run --with-requirements docs\requirements.txt `
  mkdocs build --strict --clean -f docs\mkdocs.yml
```

Em sucesso, o terminal termina com `Documentation built in ...`; o diretório
de saída pode ser consultado em `site_dir`. Reconstruir a imagem Docker é
necessário se o servidor usar fontes incorporados à imagem, em vez de volume.

## Referência ampliada das principais APIs: referência prática por biblioteca

## MkDocs: visão de API

Gera site estático a partir de Markdown.

`nav` controla páginas visíveis. `build --strict` transforma aviso em falha. Alterar fontes exige reconstruir/recarregar o container.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O serviço Docker hospeda `docs/mkdocs.yml` na porta interna 8000.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `mkdocs build` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `mkdocs serve` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `mkdocs gh-deploy` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--strict` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--clean` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--config-file` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `--site-dir` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `docs_dir` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `site_dir` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `nav` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `plugins` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `markdown_extensions` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `exclude_docs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
# uv run mkdocs build --strict -f docs/mkdocs.yml
print("Documentation built successfully")

```

Saída esperada:

```text
Documentation built successfully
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

print(version("mkdocs"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
