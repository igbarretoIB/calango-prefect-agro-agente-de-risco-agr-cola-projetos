# HTTPX

## O que é e para que serve

HTTPX oferece clientes HTTP síncronos e assíncronos, respostas tipadas e
ferramentas de transporte simulado. No projeto aparece no tratamento de erros
de integrações e em testes sem rede.

## Funcionalidades

`Client` reutiliza conexões; `MockTransport` simula respostas; `HTTPError`
agrupa erros relacionados a requisições HTTP.
`Timeout` define limites de conexão, leitura, escrita e aquisição de conexão.
`HTTPStatusError` representa erros HTTP depois de chamar `raise_for_status`;
erros de conexão e timeout são subclasses diferentes de `HTTPError`.

## Exemplo didático

```python
import httpx

def responder(request):
    return httpx.Response(200, json={"status": "ok"})

with httpx.Client(transport=httpx.MockTransport(responder)) as client:
    response = client.get("https://example.invalid/health")
    print(response.json())
```

O transporte é simulado: nenhuma chamada é enviada ao endereço fictício.

## No projeto

Trecho de tratamento em `dashboard/app.py`:

```python
except httpx.HTTPError as exc:
    logger.error("Falha HTTP ao gerar relatório: %s", type(exc).__name__)
    return no_update, "Falha ao conectar ao Prefect. Verifique o servidor."
```

O fluxo exibe erro ao usuário e não retorna um PDF fictício de sucesso.

Um teste pode simular um status de falha e confirmar que o chamador o trata:

```python
import httpx

def responder(request):
    return httpx.Response(503, request=request)

with httpx.Client(transport=httpx.MockTransport(responder)) as client:
    resposta = client.get("https://example.invalid/weather")
    try:
        resposta.raise_for_status()
    except httpx.HTTPStatusError as erro:
        print(erro.response.status_code)
```

O host `.invalid` é reservado para exemplos; `MockTransport` impede o acesso
à rede.

## APIs principais e saídas

| API | Para que serve |
|---|---|
| `httpx.Client(...)` | Mantém um cliente síncrono e reutiliza conexões. |
| `AsyncClient(...)` | Permite requisições assíncronas. |
| `MockTransport(handler)` | Injeta uma função que produz respostas para testes sem rede. |
| `Response.json()` / `raise_for_status()` | Decodifica JSON e transforma status de erro em exceção. |
| `HTTPError`, `HTTPStatusError`, `TimeoutException` | Categoriza falhas de transporte, status e tempo. |

No exemplo simulado, `print(response.json())` produz:

```text
{'status': 'ok'}
```

No segundo exemplo, `raise_for_status()` converte o status configurado em
`HTTPStatusError`; a saída impressa é `503`. Nenhum dos exemplos contata o
host `.invalid`.

## Cliente, parâmetros e limites de tempo

`httpx.get/post/...` oferecem chamadas funcionais; `httpx.Client` reutiliza
conexões e permite configurar `base_url`, `headers` e `timeout`. O parâmetro
`params` constrói a query string, `json` envia JSON, `Response.json()` decodifica
o corpo e `raise_for_status()` transforma HTTP 4xx/5xx em
`HTTPStatusError`. Configure timeout também para chamadas assíncronas.

```python
import httpx

def responder(request):
    return httpx.Response(200, request=request, json={"cidade": "Exemplo"})

with httpx.Client(
    base_url="https://example.invalid",
    timeout=httpx.Timeout(5.0, connect=2.0),
    transport=httpx.MockTransport(responder),
) as cliente:
    resposta = cliente.get("/weather", params={"dias": 3})
    resposta.raise_for_status()
    print(resposta.request.url.path, resposta.json()["cidade"])
```

```text
/weather Exemplo
```

`MockTransport` usa o `request` fornecido para criar uma resposta sem
conectar-se à rede. `Timeout` aceita limites separados para conexão, leitura,
escrita e pool, evitando uma espera sem limite.

### Cliente assíncrono

`httpx.AsyncClient` e `async with` são adequados a aplicações que já usam
`asyncio`. `await cliente.get(...)` não bloqueia o event loop enquanto aguarda
I/O. Não misture o cliente síncrono em endpoint assíncrono sem considerar o
bloqueio.

```python
import asyncio
import httpx

async def consultar():
    def responder(request):
        return httpx.Response(200, request=request, json={"status": "ok"})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(responder), timeout=5
    ) as cliente:
        resposta = await cliente.get("https://example.invalid/health")
        resposta.raise_for_status()
        return resposta.json()["status"]

print(asyncio.run(consultar()))
```

```text
ok
```

O exemplo usa transporte simulado; em serviço real, reutilize um `AsyncClient`
por ciclo de vida da aplicação em vez de criar um por requisição.

### Categorias de erro e testes

`TimeoutException` indica tempo excedido; `ConnectError` sinaliza falha de
conexão; `HTTPStatusError` decorre de `raise_for_status`; todos pertencem à
hierarquia `HTTPError`. `MockTransport` permite configurar resposta, atraso ou
exceção e confirmar o tratamento sem depender de um serviço externo. Não
capture `HTTPError` e retorne dados falsos como se fossem resposta real.

## Referência ampliada das principais APIs: referência prática por biblioteca

## HTTPX: visão de API

Cliente HTTP síncrono/assíncrono com transporte substituível.

Use `Client` ou `AsyncClient` pelo ciclo de vida do processo. `MockTransport` permite testar sem rede. Erros de status, conexão e timeout possuem classes específicas.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O painel trata `HTTPError` e falhas específicas sem retornar PDF fictício.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Client` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AsyncClient` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Request` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Response` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `post` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `stream` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `MockTransport` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Timeout` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Limits` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `raise_for_status` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `HTTPError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `HTTPStatusError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ConnectError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `TimeoutException` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import httpx
def handler(request): return httpx.Response(200,request=request,json={"status":"ok"})
with httpx.Client(transport=httpx.MockTransport(handler)) as client:
 print(client.get("https://example.invalid/health").json())

```

Saída esperada:

```text
{'status': 'ok'}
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

print(version("httpx"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
