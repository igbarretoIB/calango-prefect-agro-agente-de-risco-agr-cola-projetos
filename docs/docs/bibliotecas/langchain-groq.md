# langchain-groq

## O que é e para que serve

`langchain-groq` integra modelos disponibilizados pela Groq ao LangChain.
O projeto usa `ChatGroq` como modelo do agente de chat e do relatório.

## Funcionalidades

`ChatGroq` configura modelo, credencial, temperatura, timeout e tentativas.
Uma chamada real depende da conta, disponibilidade do modelo e rede.

## Exemplo didático

```python
import os
from langchain_groq import ChatGroq
from pydantic import SecretStr

chave = os.environ.get("GROQ_API_KEY") or os.environ.get("GROQ_API")
if not chave:
    raise RuntimeError("Configure a chave no ambiente local.")
modelo = ChatGroq(model="openai/gpt-oss-120b", api_key=SecretStr(chave), timeout=30)
print("Cliente configurado; nenhuma pergunta foi enviada.")
```

Instanciar o cliente não prova autenticação nem gera resposta. Uma invocação
poderá enviar dados externos e gerar custos; não a execute com dados sensíveis.

## No projeto

Trecho de `agente/chat.py`:

```python
model = ChatGroq(
    model=os.environ.get("GROQ_MODEL") or "openai/gpt-oss-120b",
    api_key=SecretStr(api_key),
    temperature=0,
    timeout=30,
    max_retries=1,
)
```

`GROQ_MODEL` permite selecionar um modelo habilitado na conta; sem ele, o
código usa o padrão definido pelo projeto. `SecretStr` reduz exposição
acidental da chave em representações do objeto. `temperature=0` reduz a
variação da resposta, `timeout=30` limita a espera e `max_retries=1` configura
uma repetição automática. A requisição só ocorre quando LangChain invoca o
modelo.

## APIs principais e retorno

| Argumento/API | Efeito |
|---|---|
| `ChatGroq(model=...)` | Seleciona o identificador do modelo habilitado na conta. |
| `api_key=SecretStr(...)` | Entrega a credencial ao cliente evitando sua representação textual comum. |
| `temperature` | Ajusta a variação; zero não garante verdade nem determinismo. |
| `timeout` | Limita quanto tempo aguardar a chamada. |
| `max_retries` | Limita tentativas automáticas configuradas pelo adaptador. |
| `invoke(messages)` | Envia a conversa ao provedor e devolve uma mensagem LangChain. |

O exemplo sem chamada imprime `Cliente configurado; nenhuma pergunta foi enviada.`
e não prova autenticação. Em uma chamada real, o retorno é um `AIMessage`
com conteúdo gerado pelo provedor; o texto varia por modelo, prompt e
disponibilidade. No agente, a validação do contexto ocorre antes da solicitação.

## Executar uma chamada conscientemente

```python
mensagem = modelo.invoke(
    [("human", "Resuma em uma frase o que é precipitação.")]
)
print(type(mensagem).__name__)
```

**Saída estrutural:** `AIMessage`. O conteúdo textual é gerado pelo modelo e
pode variar. Diferente da criação do cliente mostrada acima, `invoke` faz uma
requisição externa; só use depois de configurar a chave e avaliar dados,
privacidade, cotas e custos.

## Mensagens, parâmetros e streaming

`ChatGroq.invoke(...)` envia uma conversa e retorna `AIMessage`;
`ChatGroq.stream(...)` retorna partes incrementais (`AIMessageChunk`) úteis
para apresentar resposta progressivamente. `temperature`, `max_tokens`,
`timeout` e `max_retries` ajustam a chamada conforme capacidades do modelo.
Nem todo modelo aceita os mesmos parâmetros ou ferramentas; verifique os
limites ativos do provedor.

```python
from langchain_core.messages import HumanMessage, SystemMessage

mensagens = [
    SystemMessage(content="Responda brevemente."),
    HumanMessage(content="O que significa mm de chuva?"),
]
# A chamada abaixo envia mensagens ao provedor:
# resposta = modelo.invoke(mensagens)
# print(type(resposta).__name__, resposta.content)
```

O fragmento apenas monta as mensagens e não realiza acesso externo. Uma
chamada real retorna `AIMessage`; o texto é produzido pelo modelo e não tem
saída fixa que possa ser usada como teste determinístico.

### Streaming de resposta

```python
# Em um cliente `ChatGroq` configurado com credencial:
partes = modelo.stream([("human", "Defina temperatura do ar em uma frase.")])
for parte in partes:
    if parte.content:
        print(parte.content, end="", flush=True)
```

Esse exemplo, quando descomentado e executado, transmite texto em partes e
faz uma chamada externa. `stream` não garante que cada parte seja uma frase
completa; concatene os chunks antes de armazenar ou avaliar resposta final.

### Ferramentas e modelo

`bind_tools(ferramentas)` vincula schemas de ferramenta ao modelo quando o
modelo escolhido oferece suporte a tool calling. A resposta pode conter uma
solicitação de ferramenta em vez de texto final; o agente LangChain é quem
executa e devolve o resultado. O adaptador não valida a autorização de
negócio e não deve receber ferramentas irrestritas.

## Referência ampliada das principais APIs: referência prática por biblioteca

## langchain-groq: visão de API

Adaptador LangChain para modelos Groq.

`invoke` envia dados a uma API externa. `stream` retorna chunks. `temperature=0` reduz aleatoriedade, não garante resposta determinística.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `agente/chat.py` usa timeout 30, uma retry e modelo configurável por `GROQ_MODEL`.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `ChatGroq` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `invoke` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `stream` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `bind_tools` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `model` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `api_key` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `temperature` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `timeout` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `max_retries` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `max_tokens` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AIMessage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AIMessageChunk` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `SecretStr` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from pydantic import SecretStr
from langchain_groq import ChatGroq
model=ChatGroq(model="openai/gpt-oss-120b",api_key=SecretStr("example"),temperature=0)
print(type(model).__name__)

```

Saída esperada:

```text
ChatGroq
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

print(version("langchain-groq"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
