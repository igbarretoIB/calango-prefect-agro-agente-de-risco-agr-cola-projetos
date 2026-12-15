# MkDocs

## O que é e para que serve

MkDocs gera um site estático a partir de arquivos Markdown e de um arquivo de
configuração YAML. O projeto o instala com o tema MkDocs Material no ambiente
isolado da documentação.

## Funcionalidades

`mkdocs serve` apresenta uma prévia local; `mkdocs build --strict` constrói o
site e trata avisos como falhas. A opção `--site-dir` escolhe o destino gerado.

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
