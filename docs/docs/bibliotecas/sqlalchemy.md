# SQLAlchemy

## O que é e para que serve

SQLAlchemy fornece ferramentas de conexão e composição SQL. Neste repositório
aparece no arquivo auxiliar `docs/app.py`, associado ao dashboard anterior
ShopBrasil, e não ao SQLite do painel Calango.

## Funcionalidades

`create_engine` configura um mecanismo de acesso; `text` permite consultas
SQL parametrizadas. Drivers e permissões dependem do banco utilizado.

## Exemplo didático

```python
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///:memory:")
with engine.connect() as conexao:
    resultado = conexao.execute(text("SELECT :valor"), {"valor": 7})
    print(resultado.scalar_one())  # 7
engine.dispose()
```

O banco existe somente em memória, sem credenciais nem acesso de rede.
O pacote não é dependência direta declarada no manifesto principal.

## No repositório

Trecho de `docs/app.py`:

```python
from sqlalchemy import create_engine, text
```

Esse arquivo auxiliar usa PostgreSQL e parâmetros de ambiente próprios; não
execute suas consultas sem validar previamente a configuração e a autorização.
