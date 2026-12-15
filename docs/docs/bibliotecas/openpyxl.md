# openpyxl

## O que é e para que serve

openpyxl lê e escreve planilhas XLSX. O importador do Calango usa a biblioteca
para extrair o rendimento estadual de planilhas IBGE.

## Funcionalidades

`load_workbook` abre arquivos, `read_only=True` reduz uso de memória e
`iter_rows(values_only=True)` retorna valores das células.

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
```

O código percorre abas e fecha o arquivo em `finally`. `data_only=True` lê o
resultado armazenado de fórmulas, não recalcula fórmulas. Os formatos de 2024
e dos outros anos são diferentes; veja [Bases de dados](../bases_de_dados.md).
