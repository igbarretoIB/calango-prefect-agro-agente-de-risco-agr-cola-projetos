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

## APIs principais e saída

| API | Para que serve |
|---|---|
| `create_engine(url)` | Configura o acesso e o pool de conexões do banco. |
| `engine.connect()` | Abre uma conexão com escopo de contexto. |
| `text(sql)` | Marca SQL textual para execução com parâmetros nomeados. |
| `connection.execute(statement, params)` | Executa a instrução com valores separados do SQL. |
| `result.scalar_one()` | Retorna o único escalar e falha se não houver exatamente um. |
| `engine.dispose()` | Libera conexões/pool do engine. |

O exemplo didático imprime `7`; usa SQLite em memória e não abre serviço
externo. No arquivo legado, o banco pode ser PostgreSQL e usa configuração
própria; a demonstração em memória não representa as credenciais nem as
consultas desse dashboard antigo.

## Consulta parametrizada em transação

```python
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///:memory:")
with engine.begin() as connection:
    resultado = connection.execute(
        text("SELECT :valor AS leitura"),
        {"valor": 7},
    )
    print(resultado.mappings().one()["leitura"])
engine.dispose()
```

**Saída:**

```text
7
```

`engine.begin()` abre uma transação e confirma ao sair sem erro; parâmetros
nomeados são transmitidos separadamente do SQL. `mappings()` permite acessar
campos por nome. O projeto ativo não precisa desse engine: guarda os dados
em SQLite com `sqlite3`.

## Referência ampliada das principais APIs: referência prática por biblioteca

## SQLAlchemy: visão de API

ORM/Core para banco relacional.

`text()` envia SQL textual com bindparams. Core usa Engine/Connection; ORM usa Session/`Mapped` classes. A aplicação ativa usa sqlite3 diretamente.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 Mantida como referência de dashboard legado; não é o caminho ativo atual.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `create_engine` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Engine` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Connection` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Session` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `select` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `insert` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `update` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `delete` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `text` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Table` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Column` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `MetaData` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ForeignKey` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `session.commit` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `session.rollback` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `session.close` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from sqlalchemy import create_engine,text
engine=create_engine("sqlite:///:memory:")
with engine.connect() as conn:
 print(conn.execute(text("SELECT 1")).scalar_one())

```

Saída esperada:

```text
1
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

print(version("sqlalchemy"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
