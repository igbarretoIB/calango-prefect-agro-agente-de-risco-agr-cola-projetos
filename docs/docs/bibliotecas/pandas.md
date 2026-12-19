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

## APIs principais e saída

| API | Para que serve |
|---|---|
| `pd.DataFrame(...)` | Constrói uma tabela em memória. |
| `df["coluna"]` | Seleciona uma série por nome de coluna. |
| `Series.mean()` | Calcula média dos valores válidos da série. |
| `pd.read_sql(query, connection)` | Lê o resultado SQL para um DataFrame. |
| `df.to_dict("records")` | Converte as linhas em lista de dicionários. |

O exemplo didático imprime `3100.0`. No dashboard legado, `read_sql`
produz uma tabela com as colunas da consulta; no painel Calango ativo, a
leitura do SQLite usa diretamente `sqlite3`, sem depender de pandas.

## Filtragem, agregação e formato de saída

```python
import pandas as pd

dados = pd.DataFrame(
    {
        "uf": ["MG", "MG", "SP"],
        "cultura": ["Soja", "Milho", "Soja"],
        "rendimento": [3000, 4200, 3500],
    }
)
soja = dados.loc[dados["cultura"] == "Soja"]
media_uf = soja.groupby("uf")["rendimento"].mean()
print(media_uf.to_dict())
print(soja.to_dict("records"))
```

**Saída:**

```text
{'MG': 3000.0, 'SP': 3500.0}
[{'uf': 'MG', 'cultura': 'Soja', 'rendimento': 3000}, {'uf': 'SP', 'cultura': 'Soja', 'rendimento': 3500}]
```

`loc` filtra linhas, `groupby` separa grupos e `mean` agrega a coluna
numérica. O exemplo é independente dos dados do projeto; não altera a base
do painel nem calcula produtividade municipal.

## Referência ampliada das principais APIs: referência prática por biblioteca

## pandas: visão de API

Biblioteca tabular legada/mantenedora de dashboards auxiliares.

A página ativa não usa pandas como leitura principal. `loc` seleciona por rótulo, `iloc` por posição e `groupby.agg` agrega após agrupamento.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 Pandas pode ser usado em scripts auxiliares; SQLite/openpyxl são o caminho ativo.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `DataFrame` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Series` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_csv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_excel` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_csv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_excel` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `head` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `loc` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `iloc` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `query` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `groupby` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `agg` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `merge` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `concat` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `to_datetime` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `fillna` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dropna` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pivot_table` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import pandas as pd
df=pd.DataFrame({"ano":[2023,2024],"mm":[100,120]})
print(df.query("mm >= 100").shape)

```

Saída esperada:

```text
(2, 2)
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

print(version("pandas"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
