# sqlite3

## O que é e para que serve

`sqlite3` é o módulo da biblioteca padrão do Python para SQLite. O banco do
painel armazena climatologia, rendimentos e cadastro em um arquivo local.

## Funcionalidades

`connect` abre conexões; consultas parametrizadas evitam compor valores SQL
com texto; transações agrupam alterações para commit ou rollback.

## Exemplo didático

```python
import sqlite3
from contextlib import closing

with closing(sqlite3.connect(":memory:")) as db, db:
    db.execute("CREATE TABLE clima (cidade TEXT, temperatura REAL)")
    db.execute("INSERT INTO clima VALUES (?, ?)", ("Exemplo", 23.0))
    print(db.execute("SELECT temperatura FROM clima WHERE cidade = ?", ("Exemplo",)).fetchone())
```

A base em memória é descartada ao fechar a conexão; não altera arquivos.

## No projeto

Trecho de `rebuild_database`, em `src/dataset.py`:

```python
with closing(sqlite3.connect(database)) as connection:
    connection.execute("PRAGMA foreign_keys = ON")
    create_schema(connection)
    with connection:
        connection.execute("DELETE FROM clima_mensal")
```

Este trecho é parcial: o bloco real também reimporta as tabelas analíticas.
Não execute essa exclusão isoladamente. Faça backup antes de reimportar.
