# Requests

## O que é e para que serve

Requests é uma biblioteca HTTP síncrona. No Calango, consulta a API climática
interna e os provedores meteorológicos.

## Funcionalidades

`get` recebe URL, parâmetros e timeout; `raise_for_status` sinaliza códigos
HTTP de erro, e `json()` decodifica uma resposta JSON.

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
