# pandas

## O que é e para que serve

pandas oferece estruturas tabulares para análise de dados. Neste repositório,
aparece no arquivo auxiliar `docs/app.py`, que descreve um dashboard anterior
do ShopBrasil; não é a base de dados do painel Calango.

## Funcionalidades

`DataFrame` organiza linhas e colunas; filtros selecionam registros; agregações
como `mean` resumem valores. `read_sql` pode carregar resultados de consultas.

## Exemplo didático

```python
import pandas as pd

dados = pd.DataFrame({"ano": [2023, 2024], "rendimento": [3000, 3200]})
print(dados["rendimento"].mean())  # 3100.0
```

São valores fictícios. Este pacote não é uma dependência direta declarada no
manifesto principal; sua presença depende do ambiente em uso.

## No repositório

Trecho de `docs/app.py`:

```python
import pandas as pd
```

O arquivo auxiliar consulta outros bancos e está excluído das páginas Markdown
do MkDocs. Não o confunda com `dashboard/app.py`, o painel agroclimático.
