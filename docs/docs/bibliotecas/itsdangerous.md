# ItsDangerous

## O que é e para que serve

ItsDangerous assina dados para detectar alterações. Não criptografa o conteúdo:
quem recebe um token pode ser capaz de lê-lo, mesmo sem poder assiná-lo.

## Funcionalidades

`URLSafeSerializer` cria tokens adequados para transporte textual; `loads`
verifica a assinatura e lança `BadSignature` em caso de adulteração.
Um `salt` separa finalidades criptográficas quando a mesma chave é usada em
mais de um contexto. `dumps` e `loads` precisam usar a mesma chave e salt.
Assinar comprova integridade, mas não confidencialidade nem autorização do
usuário.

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

Ao atualizar os dados, o painel serializa e assina o recorte do relatório:

```python
return conteudo, contexto, assinador.dumps(snapshot)
```

Ao baixar o PDF, o callback valida a assinatura antes de usar o token:

```python
try:
    snapshot = assinador.loads(token)
except BadSignature:
    return (
        no_update,
        "Os dados do relatório expiraram ou são inválidos. Atualize o clima.",
    )
```

`dumps` impede que o cliente altere silenciosamente o recorte, e `loads`
verifica a assinatura antes de devolver os dados. Como a chave é gerada em
memória no início do servidor, reiniciar o processo invalida tokens anteriores.

Padrão mínimo de validação, sem tratar falha de assinatura como sucesso:

```python
try:
    selecao = assinador.loads(token)
except BadSignature:
    selecao = None
```

Em uma aplicação real, a resposta à falha deve seguir a política de erro do
serviço; não use `None` como se fosse uma seleção validada.

## APIs principais e saídas

| API | Função |
|---|---|
| `URLSafeSerializer(secret, salt=...)` | Cria o serializador assinado para um propósito definido. |
| `dumps(obj)` | Serializa e assina o objeto, retornando texto transportável. |
| `loads(token)` | Valida a assinatura e recupera o objeto original. |
| `BadSignature` | Informa que não foi possível validar a integridade. |

O primeiro exemplo imprime `Exemplo` e, ao adulterar o token, imprime
`Assinatura inválida`. Os tokens preservam integridade, não ocultam dados;
não coloque informação confidencial neles sem uma camada apropriada de
proteção.

## Validade temporal

Para tokens que expiram, `URLSafeTimedSerializer` acrescenta um carimbo de
tempo assinado:

```python
from itsdangerous import URLSafeTimedSerializer

assinador_temporal = URLSafeTimedSerializer("chave-de-exemplo", salt="sessao")
token = assinador_temporal.dumps({"cidade": "Exemplo"})
dados = assinador_temporal.loads(token, max_age=3600)
print(dados["cidade"])
```

**Saída:**

```text
Exemplo
```

`max_age` é expresso em segundos; token expirado ou adulterado levanta
`BadSignature`/`SignatureExpired`. O Calango usa `URLSafeSerializer` com uma
chave de processo para proteger o snapshot do PDF; reiniciar o painel invalida
assinaturas anteriores.

## Serializadores, salt e política de expiração

`Serializer` assina payloads em formato de bytes/string; `URLSafeSerializer`
é adequado a tokens transportados em URL; `URLSafeTimedSerializer` adiciona
data de emissão. Use `salt` diferente para finalidades distintas. A chave
deve vir de uma variável de ambiente ou gerenciador de segredos, ser estável
entre processos que precisam validar o mesmo token e ser rotacionada por um
procedimento explícito.

```python
from itsdangerous import URLSafeTimedSerializer

serializer = URLSafeTimedSerializer(
    "somente-chave-de-exemplo",
    salt="convite-v1",
)
token = serializer.dumps({"usuario_id": 42})
dados = serializer.loads(token, max_age=900)
print(dados["usuario_id"])
```

```text
42
```

`max_age=900` limita o token a quinze minutos. Token adulterado lança
`BadSignature`; token expirado lança `SignatureExpired`, que é uma subclasse
de `BadSignature`. O exemplo mostra integridade temporal, não autenticação da
pessoa nem autorização para um recurso.

### Tratar tokens inválidos com precisão

`loads` não deve ser envolvido por um `except Exception` amplo. Trate erros
de assinatura/expiração como entrada inválida e mantenha falhas inesperadas
visíveis para observabilidade.

```python
from itsdangerous import BadSignature, SignatureExpired

try:
    dados = serializer.loads(token, max_age=900)
except SignatureExpired:
    print("Token expirado")
except BadSignature:
    print("Token inválido")
else:
    print("Token válido:", dados["usuario_id"])
```

A saída depende do token e do tempo da chamada. `dumps` permite serializar
objetos JSON compatíveis; não inclua dados secretos, pois o conteúdo assinado
não é criptografado. Uma assinatura válida também não substitui autorização
no servidor.

## Referência ampliada das principais APIs: referência prática por biblioteca

## ItsDangerous: visão de API

Assina e valida dados serializáveis; não criptografa.

Assinatura detecta adulteração, mas o payload pode ser decodificado. Use secret forte, salt por finalidade e chave estável enquanto o token deve ser válido.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O painel assina o snapshot do relatório com uma chave gerada em memória.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `URLSafeSerializer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `URLSafeTimedSerializer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Serializer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `TimedSerializer` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dumps` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `loads` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `max_age` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `salt` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BadSignature` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `SignatureExpired` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `BadTimeSignature` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from itsdangerous import URLSafeSerializer, BadSignature
signer=URLSafeSerializer("example-only")
token=signer.dumps({"cidade":"Exemplo"})
print(signer.loads(token))
try: signer.loads(token+"x")
except BadSignature: print("invalid")

```

Saída esperada:

```text
{'cidade': 'Exemplo'}
invalid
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

print(version("itsdangerous"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
