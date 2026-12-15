# pypdf

## O que é e para que serve

pypdf lê e manipula documentos PDF. O projeto o utiliza para verificar PDFs
gerados, contando páginas e extraindo texto em testes.

## Funcionalidades

`PdfReader` aceita arquivo ou fluxo de bytes; `pages` acessa as páginas e
`extract_text` tenta recuperar o texto presente.

## Exemplo didático

```python
from pathlib import Path
from pypdf import PdfReader

caminho = Path("exemplo.pdf")
if caminho.exists():
    leitor = PdfReader(caminho)
    print("Páginas:", len(leitor.pages))
    print(leitor.pages[0].extract_text() if leitor.pages else "PDF vazio")
else:
    print("Crie ou selecione um PDF local antes de executar.")
```

Extração de texto não é OCR e pode falhar para páginas compostas por imagens.

## No projeto

Trecho de `dashboard/test_relatorio.py`, após a geração do PDF em memória:

```python
texto = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
assert "Condições" in texto
assert "Chuva:" in texto
```

O teste importa `BytesIO` e `PdfReader`; `pdf` contém os bytes produzidos pelo
Playwright. As verificações conferem o texto, mas não garantem qualidade visual.
