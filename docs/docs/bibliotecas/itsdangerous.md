# ItsDangerous

## O que é e para que serve

ItsDangerous assina dados para detectar alterações. Não criptografa o conteúdo:
quem recebe um token pode ser capaz de lê-lo, mesmo sem poder assiná-lo.

## Funcionalidades

`URLSafeSerializer` cria tokens adequados para transporte textual; `loads`
verifica a assinatura e lança `BadSignature` em caso de adulteração.

## Exemplo didático

```python
from itsdangerous import BadSignature, URLSafeSerializer

assinador = URLSafeSerializer("chave-exclusivamente-de-exemplo")
token = assinador.dumps({"cidade": "Exemplo"})
print(assinador.loads(token)["cidade"])
try:
    assinador.loads(token + "alterado")
except BadSignature:
    print("Assinatura inválida")
```

A chave fixa é apenas didática. Em aplicações reais, use segredo forte e não
inclua dados confidenciais apenas por estarem assinados.

## No projeto

Trecho de `criar_app`, em `dashboard/app.py`:

```python
assinador = URLSafeSerializer(secrets.token_hex(32), salt="relatorio-painel")
```

O recorte do relatório é assinado no servidor e validado ao gerar o PDF. Como
o segredo é gerado em memória, reiniciar o processo invalida tokens anteriores.
