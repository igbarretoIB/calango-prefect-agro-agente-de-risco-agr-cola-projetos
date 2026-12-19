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

## APIs principais e saída

| API | Função |
|---|---|
| `PdfReader(path_or_stream)` | Abre PDF de arquivo ou de objeto binário em memória. |
| `reader.pages` | Itera as páginas e permite consultar sua quantidade. |
| `page.extract_text()` | Extrai texto acessível da página; não executa OCR. |
| `reader.metadata` | Lê metadados existentes no documento. |
| `BytesIO(pdf)` | Apresenta os bytes gerados sem gravar arquivo temporário. |

Quando o exemplo encontra `exemplo.pdf`, imprime `Páginas: N` e o texto
recuperado da primeira página. Se não encontrar arquivo, imprime a instrução
para selecioná-lo. No teste do projeto, `extract_text` é usado para confirmar
conteúdo relevante, não layout, cores ou fidelidade dos gráficos.

## Criar ou copiar páginas em memória

`PdfWriter` permite compor um documento a partir de páginas de um `PdfReader`.
Este exemplo trabalha apenas em memória:

```python
from io import BytesIO
from pypdf import PdfReader, PdfWriter

leitor = PdfReader("entrada.pdf")
escritor = PdfWriter()
escritor.add_page(leitor.pages[0])
saida = BytesIO()
escritor.write(saida)
print(saida.getvalue()[:5])
```

**Saída esperada:**

```text
b'%PDF-'
```

`PdfWriter.add_page` inclui a página e `write` serializa o resultado para o
fluxo. O arquivo precisa existir e ser um PDF válido; o código de exemplo não
é executado no build da documentação.

## Metadados, mesclagem e rotação

`PdfReader` lê páginas e metadados; `PdfWriter` cria ou combina documentos.
`add_page` copia uma página, `append` inclui documento, `merge` sobrepõe
conteúdo em página e `add_metadata` grava propriedades básicas. `rotate`
ajusta orientação em incrementos compatíveis. O texto extraído pode ser vazio
em PDF escaneado, pois pypdf não implementa OCR.

```python
from io import BytesIO
from pypdf import PdfReader, PdfWriter

entrada = PdfReader("relatorio.pdf")
escritor = PdfWriter()
escritor.append(entrada)
escritor.add_metadata({"/Title": "Cópia de demonstração"})
saida = BytesIO()
escritor.write(saida)
resultado = PdfReader(BytesIO(saida.getvalue()))
print(len(resultado.pages), resultado.metadata.title)
```

O arquivo de entrada precisa existir; o código escreve a cópia apenas na
memória. O número de páginas é preservado e o título passa a ser
`Cópia de demonstração`. Não sobrescreva o original antes de validar a saída.

### Inspecionar e extrair conteúdo

`reader.pages` é uma sequência; `page.extract_text()` tenta extrair texto
embutido, `reader.metadata` expõe metadados, e `page.mediabox` informa a
caixa de página. Extração é adequada para testes de presença de conteúdo,
mas não verifica fontes, layout, cor, quebras ou legibilidade visual.

```python
from pypdf import PdfReader

leitor = PdfReader("relatorio.pdf")
for numero, pagina in enumerate(leitor.pages, start=1):
    texto = pagina.extract_text() or ""
    print(numero, len(texto), pagina.mediabox.width, pagina.mediabox.height)
```

Os números dependem do PDF de entrada. O `or ""` trata página sem texto
extraível, não classifica-a como vazia visualmente. Para PDFs não confiáveis,
considere limites de tamanho/páginas e trate erros de leitura explicitamente.

## Referência ampliada das principais APIs: referência prática por biblioteca

## pypdf: visão de API

Lê, escreve, mescla e extrai PDF.

`extract_text` não faz OCR. PDFs compostos por imagem podem não produzir texto. `PdfWriter` pode montar um novo PDF em memória.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 Testes verificam o texto do PDF gerado pelo Playwright usando `PdfReader(BytesIO(...))`.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `PdfReader` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `PdfWriter` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `PageObject` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `pages` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `metadata` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `extract_text` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `add_page` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `append` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `merge` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `rotate` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `add_metadata` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `write` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `strict` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `XrefStreamError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from io import BytesIO
from pypdf import PdfWriter
writer=PdfWriter(); writer.add_blank_page(width=200,height=200)
bio=BytesIO(); writer.write(bio)
print(bio.getvalue()[:5])

```

Saída esperada:

```text
b'%PDF-'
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

print(version("pypdf"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
