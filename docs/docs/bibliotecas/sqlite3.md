# sqlite3

## O que é e para que serve

`sqlite3` é o módulo da biblioteca padrão do Python para SQLite. O banco do
painel armazena climatologia, rendimentos e cadastro em um arquivo local.

## Funcionalidades

`connect` abre conexões; consultas parametrizadas evitam compor valores SQL
com texto; transações agrupam alterações para commit ou rollback.
`execute` executa uma instrução, `executemany` aplica uma instrução a vários
registros e `fetchone`/`fetchall` leem resultados. O contexto `with connection`
faz commit se o bloco terminar normalmente e rollback se ocorrer exceção;
fechar a conexão é uma operação separada.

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
        municipalities = import_climate(connection, climate)
        count = 0
        for year in (2023, 2024, 2025):
            year_count = 0
            for row in productivity_rows(productivity / f"{year}.xlsx", year):
                connection.execute(
                    "INSERT INTO produtividade_estadual VALUES (?, ?, ?, ?, ?)", row
                )
                count += 1
                year_count += 1
            if not year_count:
                raise ValueError(f"Nenhum dado estadual encontrado para {year}.")
```

O código real apaga e recria as tabelas analíticas dentro de uma transação e
reimporta clima e rendimentos. O loop percorre os arquivos de 2023 a 2025,
usa placeholders para inserir cada linha e falha se um ano não produzir
registros. A transação confirma tudo se não houver erro ou reverte as
alterações em caso de falha. Não execute a exclusão isoladamente; faça backup
antes de reimportar.

Padrão para inserir vários valores sem montar SQL por concatenação:

```python
db.executemany(
    "INSERT INTO clima VALUES (?, ?)",
    [("Exemplo A", 22.0), ("Exemplo B", 24.5)],
)
```

O exemplo pressupõe a tabela em memória criada acima. Os placeholders `?`
devem corresponder à forma de parâmetros aceita pelo driver SQLite.

## APIs principais e saída

| API | Para que serve |
|---|---|
| `sqlite3.connect(path)` | Abre ou cria arquivo SQLite; `":memory:"` cria base temporária. |
| `Connection.execute(sql, params)` | Executa uma instrução com parâmetros separados do SQL. |
| `Connection.executemany(sql, rows)` | Executa a mesma instrução para vários registros. |
| `Connection.executescript(sql)` | Executa script de schema/DDL. |
| `Cursor.fetchone()` / `fetchall()` | Recupera uma ou várias linhas. |
| `Connection.row_factory = sqlite3.Row` | Permite acessar colunas por nome. |
| `with connection:` | Confirma a transação em sucesso e reverte em exceção. |

O exemplo didático imprime `(23.0,)`. A forma de tupla decorre da consulta
de uma coluna; com `sqlite3.Row`, o valor também pode ser lido pelo nome da
coluna. O fechamento da conexão é separado do término da transação.

## Linhas nomeadas e consultas parametrizadas

`Connection.row_factory = sqlite3.Row` permite acessar resultados por nome
ou índice. Sempre passe valores em `params` (placeholders `?`) em vez de
concatenar texto SQL, tanto para evitar problemas de quoting quanto para
separar instrução e dados. `fetchone()` retorna uma linha ou `None`.

```python
import sqlite3
from contextlib import closing

with closing(sqlite3.connect(":memory:")) as db, db:
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE cidades (codigo INTEGER, nome TEXT)")
    db.execute("INSERT INTO cidades VALUES (?, ?)", (3106200, "Belo Horizonte"))
    linha = db.execute(
        "SELECT nome FROM cidades WHERE codigo = ?", (3106200,)
    ).fetchone()
    print(linha["nome"], linha[0])
```

```text
Belo Horizonte Belo Horizonte
```

O contexto `with db:` confirma a transação em sucesso; `closing` fecha a
conexão. Nunca monte a condição com `f"...{entrada}..."` para valores do
usuário.

### Inserção em lote e rollback

`executemany` envia várias linhas para uma mesma instrução. Uma transação
agrupa alterações: se a exceção sair do bloco `with connection`, as
alterações daquele bloco são revertidas. Erros devem ser tratados na camada
que consegue informar o usuário ou registrar a falha; não esconda a exceção.

```python
import sqlite3
from contextlib import closing

with closing(sqlite3.connect(":memory:")) as db:
    db.execute("CREATE TABLE clima (cidade TEXT, chuva REAL)")
    with db:
        db.executemany(
            "INSERT INTO clima VALUES (?, ?)",
            [("A", 10.0), ("B", 15.0)],
        )
    print(db.execute("SELECT COUNT(*) FROM clima").fetchone()[0])
```

```text
2
```

Para um arquivo persistente, use caminho explícito, habilite as restrições
necessárias (como `PRAGMA foreign_keys = ON`) em cada conexão e proteja
migrações ou reconstruções do banco com backup. `":memory:"` existe somente
enquanto a conexão que o criou estiver aberta.

## Referência ampliada das principais APIs: referência prática por biblioteca

## sqlite3: visão de API

Módulo padrão do Python para banco SQLite local.

Placeholders `?` separam SQL de dados. `with connection:` cria transação que confirma ou reverte. `:memory:` não persiste. `PRAGMA foreign_keys=ON` precisa ser aplicado em cada conexão.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `src/dataset.py` recria tabelas, importa clima/rendimento e protege lotes em transação.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `connect` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `execute` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `executemany` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `executescript` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fetchone` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fetchmany` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fetchall` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `row_factory` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `sqlite3.Row` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Connection.commit` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `rollback` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `PRAGMA` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `backup` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `close` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import sqlite3
from contextlib import closing
with closing(sqlite3.connect(":memory:")) as db:
 db.execute("CREATE TABLE clima(chuva REAL)")
 db.execute("INSERT INTO clima VALUES (?)",(12.5,))
 print(db.execute("SELECT chuva FROM clima").fetchone())

```

Saída esperada:

```text
(12.5,)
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

print(version("sqlite3"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
