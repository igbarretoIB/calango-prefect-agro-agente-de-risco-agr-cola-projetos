# Requests

## O que é e para que serve

Requests é uma biblioteca HTTP síncrona. No Calango, consulta a API climática
interna e os provedores meteorológicos.

## Funcionalidades

`get` recebe URL, parâmetros e timeout; `raise_for_status` sinaliza códigos
HTTP de erro, e `json()` decodifica uma resposta JSON.
`params` codifica filtros na query string, `headers` envia metadados e
`Session` reutiliza conexões e cabeçalhos. Uma resposta HTTP bem-sucedida ainda
pode conter JSON inválido ou dados fora do contrato esperado.

## Exemplo didático

```python
import requests

try:
    resposta = requests.get("http://127.0.0.1:8000/health", timeout=5)
    resposta.raise_for_status()
    print(resposta.json())
except requests.RequestException as erro:
    print("API indisponível:", type(erro).__name__)
```

Inicie a API local antes. Não imprima URLs ou parâmetros que possam conter
chaves quando lidar com provedores autenticados.

## No projeto

Trecho de `consultar_clima`, em `dashboard/servicos.py`:

```python
response = requests.get(
    f"{api_url.rstrip('/')}/v1/weather",
    params={"latitude": cidade.latitude, "longitude": cidade.longitude},
    timeout=(5, 35),
)
response.raise_for_status()
payload = response.json()
```

Os dois valores do timeout limitam conexão e leitura. A função também valida
se o JSON é um objeto; falhas são apresentadas pelo painel.

Para inspecionar uma resposta simulada localmente, sem chamar um serviço:

```python
from unittest.mock import Mock

resposta = Mock(status_code=200)
resposta.json.return_value = {"daily": []}
print(resposta.json()["daily"])
```

Esse padrão é útil em testes unitários. Para testes de integração, use o
cliente real apenas contra serviços de teste autorizados e com timeout finito.

## APIs principais e saídas

| API | Função |
|---|---|
| `requests.get(url, params=..., timeout=...)` | Envia GET com query string e limite de espera. |
| `Response.raise_for_status()` | Lança exceção para resposta HTTP de erro. |
| `Response.json()` | Decodifica o corpo JSON. |
| `requests.Session()` | Reutiliza conexões e cabeçalhos entre requisições. |
| `requests.RequestException` | Base das exceções de requisição da biblioteca. |

Se a API local estiver ativa, o primeiro exemplo imprime o JSON do health
check, `{'status': 'ok'}`; se estiver indisponível, imprime o tipo da exceção.
O teste com `Mock` imprime `[]` e não faz conexão de rede.

## Exemplo por etapas: sessão e validação

```python
import requests

with requests.Session() as sessao:
    resposta = sessao.get(
        "http://127.0.0.1:8000/health",
        headers={"Accept": "application/json"},
        timeout=(3, 10),
    )
    resposta.raise_for_status()
    payload = resposta.json()
    if not isinstance(payload, dict):
        raise ValueError("A API deveria devolver um objeto JSON.")
    print(payload.get("status"))
```

O exemplo imprime `ok` quando a API local de saúde está disponível. `Session`
reutiliza recursos HTTP, `timeout=(3, 10)` limita conexão e leitura,
`raise_for_status` rejeita `4xx/5xx`, e `json()` decodifica o corpo. A chamada
continua precisando validar a estrutura da resposta: status `200` não garante
que o corpo cumpre o contrato esperado.

## Métodos HTTP e interpretação de respostas

Além de `get`, Requests fornece `post`, `put`, `patch` e `delete`.
`params` codifica query strings; `json` serializa um corpo JSON; `data` envia
formulários ou bytes; `headers` define cabeçalhos. `Response.status_code`,
`headers`, `text`, `content` e `json()` expõem diferentes aspectos da
resposta. Configure sempre timeout para chamadas de rede e chame
`raise_for_status()` antes de tratar o corpo como sucesso.

```python
import requests
from unittest.mock import Mock

resposta = Mock(status_code=200)
resposta.headers = {"Content-Type": "application/json"}
resposta.json.return_value = {"daily": [{"rain_mm": 4.0}]}
payload = resposta.json()
print(resposta.status_code, payload["daily"][0]["rain_mm"])
```

```text
200 4.0
```

O mock exercita a leitura do objeto sem rede; não substitui um teste de
integração contra a API contratada. Em uso real, `requests.get(...,
params={"latitude": ..., "longitude": ...}, timeout=(5, 35))` transforma os
parâmetros em query string e limita conexão/leitura.

### Sessões, autenticação e cabeçalhos comuns

`Session` reutiliza conexões e mantém cabeçalhos/cookies entre chamadas.
É útil para várias requisições ao mesmo host. Configure credenciais pelo
ambiente e evite registrá-las em logs. `Response.raise_for_status()` gera
`HTTPError` em respostas 4xx/5xx; `RequestException` cobre falhas de transporte.

```python
with requests.Session() as sessao:
    sessao.headers.update({"Accept": "application/json"})
    resposta = sessao.get(
        "http://127.0.0.1:8000/health",
        timeout=(3, 10),
    )
    resposta.raise_for_status()
    estado = resposta.json()["status"]
```

Com a API local de saúde ativa, `estado` vale `"ok"`. O bloco `with` fecha a
sessão ao sair. Não use `verify=False` para contornar certificado TLS; corrija
o certificado ou a configuração confiável.

### Upload e envio de JSON

Para JSON use `json=...`, não concatene manualmente strings; para arquivo,
use `files=...` com o handle aberto durante a requisição. `json()` pode
lançar erro quando o corpo não é JSON, mesmo com status de sucesso. Valide o
schema da resposta na camada de aplicação.

```python
payload = {"cidade": "Exemplo", "variaveis": ["temperature_2m"]}
requisicao = requests.Request(
    "GET", "https://api.example.invalid/weather", params=payload
).prepare()
print(requisicao.url)
```

O domínio `.invalid` é reservado e a chamada preparada não é enviada. O
resultado ilustra a codificação da query string; a ordem dos parâmetros não
deve ser usada como contrato.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Requests: visão de API

Cliente HTTP síncrono simples.

Defina timeout para conexão/leitura. `raise_for_status()` transforma respostas HTTP em exceção. O JSON ainda precisa ser validado, pois status 200 não garante contrato esperado.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `dashboard/servicos.py` consulta `/v1/weather` com timeout e valida a estrutura JSON.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `get` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `post` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `put` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `patch` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `delete` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Session` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Request` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Response` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `raise_for_status` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `json` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `params` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `headers` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `timeout` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `auth` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RequestException` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `HTTPError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import requests
req=requests.Request("GET","https://example.invalid/weather",params={"dias":3}).prepare()
print(req.method,req.url)

```

Saída esperada:

```text
GET https://example.invalid/weather?dias=3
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

print(version("requests"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
