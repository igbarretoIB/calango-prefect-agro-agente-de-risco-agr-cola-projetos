# openpyxl

## O que é e para que serve

openpyxl lê e escreve planilhas XLSX. O importador do Calango usa a biblioteca
para extrair o rendimento estadual de planilhas IBGE.

## Funcionalidades

`load_workbook` abre arquivos, `read_only=True` reduz uso de memória e
`iter_rows(values_only=True)` retorna valores das células.
`workbook.sheetnames` lista as abas e `workbook[sheetname]` seleciona uma.
`data_only=True` lê valores em cache das fórmulas quando existentes; não
recalcula fórmulas nem atualiza a planilha.

## Exemplo didático

```python
from openpyxl import Workbook

planilha = Workbook()
aba = planilha.active
aba.append(["Ano", "Rendimento"])
aba.append([2024, 3000])
print(list(aba.values))
planilha.close()
```

Os dados são fictícios e o exemplo não grava arquivo.

## No projeto

Trecho de `productivity_rows`, em `src/dataset.py`:

```python
workbook = load_workbook(path, read_only=True, data_only=True)
try:
    for sheet in workbook:
        if sheet.title == "Notas":
            continue
        rows = sheet.iter_rows(values_only=True)
finally:
    workbook.close()
```

`read_only=True` permite percorrer arquivos grandes sem carregar todas as
células para edição; `values_only=True` fornece os valores sem objetos
`Cell`. O projeto ignora a aba de notas, valida os cabeçalhos e interpreta os
formatos anuais para obter UF, cultura e rendimento. `finally` fecha o
workbook mesmo se a validação falhar. `data_only=True` lê valores previamente
calculados, não recalcula fórmulas. Veja [Bases de dados](../bases_de_dados.md).

## APIs principais e saída

| API | Função |
|---|---|
| `Workbook()` | Cria uma pasta de trabalho em memória para geração/testes. |
| `load_workbook(path, read_only=True)` | Abre um XLSX para leitura com menor uso de memória. |
| `workbook.sheetnames` / `workbook[sheet]` | Lista e seleciona abas. |
| `sheet.iter_rows(values_only=True)` | Itera tuplas de valores sem criar objetos `Cell`. |
| `workbook.close()` | Libera o arquivo mesmo após leitura parcial. |

O exemplo didático com `aba.append(...)` imprime:

```text
[('Ano', 'Rendimento'), (2024, 3000)]
```

No importador real, cada tupla é interpretada conforme o cabeçalho e a
unidade da planilha; arquivos de entrada diferentes podem produzir linhas
diferentes.

## Leitura por linhas e tratamento de recursos

```python
from openpyxl import load_workbook

workbook = load_workbook("dados.xlsx", read_only=True, data_only=True)
try:
    sheet = workbook["2024"]
    for row in sheet.iter_rows(min_row=1, values_only=True):
        print(row)
finally:
    workbook.close()
```

Cada `row` é uma tupla na ordem das colunas. `min_row` permite pular linhas
de título; `values_only=True` evita instanciar objetos `Cell`. `read_only`
é apropriado à leitura em lote, mas não permite editar células; para gravar,
use `Workbook`, `worksheet.append(...)` e `workbook.save(caminho)`. O modo
`data_only=True` lê resultados de fórmulas previamente salvos no arquivo.

## Criar, editar e salvar uma pasta de trabalho

`Workbook()` cria uma pasta nova; `create_sheet` adiciona aba; `append`
acrescenta linhas; `cell(row, column, value=...)` acessa uma célula por
índice; `save` grava o arquivo. `Font`, `PatternFill` e `Alignment` ajustam
apresentação, não alteram o valor da célula.

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

wb = Workbook()
ws = wb.active
ws.title = "Resumo"
ws.append(["Município", "Chuva (mm)"])
ws.append(["Exemplo", 18.5])
ws["A1"].font = Font(bold=True)
ws["B1"].fill = PatternFill("solid", fgColor="D9EAD3")
print(ws.max_row, ws.max_column, ws["B2"].value)
wb.close()
```

```text
2 2 18.5
```

O exemplo demonstra criação em memória, escrita por linha e estilo de
cabeçalho; não salva um arquivo no disco. `ws["B2"]` usa notação A1 e
`cell(2, 2)` acessa a mesma célula.

### Fórmulas, dimensões e filtros

Uma célula pode receber fórmula como string iniciada por `=`. openpyxl grava
a fórmula, mas não calcula o resultado. `freeze_panes` fixa cabeçalhos;
`auto_filter.ref` ativa filtros na interface do Excel.

```python
from openpyxl import Workbook

wb = Workbook()
ws = wb.active
ws.append(["Cultura", "Rendimento", "Projeção"])
ws.append(["Milho", 5000, "=B2*1.05"])
ws.freeze_panes = "A2"
ws.auto_filter.ref = ws.dimensions
print(ws["C2"].value, ws.freeze_panes, ws.auto_filter.ref)
wb.close()
```

```text
=B2*1.05 A2 A1:C2
```

Para ler o valor calculado, abra uma planilha previamente calculada com
`load_workbook(..., data_only=True)`. Se não houver valor de fórmula em cache,
o retorno pode ser `None`; não interprete isso como erro de leitura dos dados
brutos.

## Referência ampliada das principais APIs: referência prática por biblioteca

## openpyxl: visão de API

Lê e escreve arquivos XLSX.

`read_only=True` reduz memória. `data_only=True` lê fórmula em cache e não recalcula. `iter_rows(values_only=True)` retorna tuplas. `close()` deve ser chamado por `finally`.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `src/dataset.py` percorre abas de produtividade, ignora notas e lê valores em modo read-only.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Workbook` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `load_workbook` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `worksheet.append` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `create_sheet` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `cell` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `iter_rows` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `sheetnames` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `freeze_panes` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `auto_filter` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Font` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `PatternFill` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `save` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `close` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `data_only` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `read_only` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from openpyxl import Workbook
wb=Workbook(); ws=wb.active
ws.append(["Ano","Rendimento"]); ws.append([2024,3000])
print(ws["B2"].value,ws.max_row)
wb.close()

```

Saída esperada:

```text
3000 2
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

print(version("openpyxl"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
