# SDK Groq

## Groq: o que é e como funciona

Groq oferece uma API de inferência para executar modelos de linguagem em sua
infraestrutura. A aplicação envia uma requisição autenticada com o modelo e as
mensagens; o serviço processa a entrada e retorna uma resposta. Modelos,
disponibilidade, limites e cobrança variam por conta e podem mudar. Consulte
a [visão geral oficial](https://console.groq.com/docs/overview).

No Calango Agro, `agente/chat.py` cria um cliente `ChatGroq` por meio de
`langchain-groq` e fornece ao agente o contexto climático e de produtividade
selecionado. Ele é usado pelo chat de clima e pela análise do relatório.
O modo de seguro simulado local não precisa chamar a Groq. Os resultados da
IA exigem revisão humana e não são laudo ou previsão municipal validada.

## Criar uma chave de API Groq

1. Acesse o [GroqCloud](https://console.groq.com/), crie uma conta ou entre
   na sua conta e conclua as verificações solicitadas pelo serviço.
2. Abra [API Keys](https://console.groq.com/keys) e escolha criar uma nova
   chave. Informe os dados solicitados pela interface.
3. Copie a chave apresentada e guarde-a em local seguro; não a cole em
   mensagens, capturas ou arquivos versionados. A interface e a exibição da
   chave podem mudar.
4. Configure `GROQ_API_KEY` no ambiente do painel. Para Docker ou execução
   local, siga [Chaves de API: configurar o painel](../chaves_api.md#2-configurar-o-painel-local-ou-docker).
   `GROQ_API` também é aceito pelo projeto, mas não é necessário definir ambos.
5. Se desejar, configure `GROQ_MODEL` com um modelo disponível para sua conta.
   Sem essa variável, o código usa `openai/gpt-oss-120b`; confirme sua
   disponibilidade e compatibilidade no provedor.
6. Depois de aplicar a configuração ao painel, selecione cidade e cultura
   cadastradas e faça uma pergunta de teste sem dados pessoais no modo de
   clima. A chamada usa rede e pode consumir a franquia ou gerar custos.

Se a autenticação falhar, confira se a chave está ativa e foi aplicada ao
processo; para erro de modelo, confira o nome e o acesso da conta. Não
compartilhe valores de variáveis ou logs com credenciais. O
[início rápido oficial](https://console.groq.com/docs/quickstart) explica a
criação e o uso de chaves.

## O que é e para que serve

O pacote `groq` fornece o cliente e as exceções da API Groq. O projeto utiliza
o cliente de modelo por meio de `langchain-groq` e trata erros do SDK na UI.

## Funcionalidades

Tipos como `GroqError` e `NotFoundError` ajudam a diferenciar falhas de modelo
e outras falhas da API; detalhes internos não devem ser exibidos ao usuário.
O cliente também expõe operações síncronas e assíncronas, configurações de
timeout e exceções por categoria HTTP. No Calango, não é necessário construir
um cliente Groq separado para o chat: `ChatGroq` adapta o provedor ao fluxo
LangChain já utilizado.

## Exemplo didático sem chamada

```python
from groq import GroqError, NotFoundError

print(issubclass(NotFoundError, GroqError))
```

Isso apenas inspeciona tipos locais. Não verifica disponibilidade de modelo.

## No projeto

Trecho dos imports em `dashboard/app.py`:

```python
from groq import GroqError, NotFoundError
```

O callback mostra uma orientação específica quando um modelo ou endpoint
não é encontrado. O pacote é instalado como dependência do ecossistema Groq;
consulte o lockfile antes de mudar versões.

Trecho real dos `except` do callback em `dashboard/app.py`; o bloco `try`
anterior executa a chamada ao agente:

```python
except NotFoundError:
    logger.error("Modelo ou endpoint Groq indisponivel.")
    return (
        no_update,
        no_update,
        "Modelo ou endpoint Groq indisponível. Verifique GROQ_MODEL, "
        "a configuração da API e o acesso da conta.",
        no_update,
    )
except (GroqError, ValueError, RuntimeError, KeyError, TypeError) as exc:
    logger.error("Falha na conversa (%s): %s", modo, type(exc).__name__)
```

`NotFoundError` recebe orientação específica sobre modelo e endpoint. O bloco
mais geral registra apenas o tipo do erro e mostra uma mensagem controlada;
não grava prompt, resposta nem credencial.

## Cliente direto e formato da resposta

O painel usa `ChatGroq`, mas a classe `Groq` também permite chamar a API sem
o adaptador LangChain:

```python
import os
from groq import Groq

cliente = Groq(api_key=os.environ["GROQ_API_KEY"])
resposta = cliente.chat.completions.create(
    model=os.environ["GROQ_MODEL"],
    messages=[{"role": "user", "content": "Responda em uma frase."}],
    temperature=0,
)
print(resposta.choices[0].message.content)
```

Esse exemplo envia a mensagem a um serviço externo, exige chave e modelo
habilitado e pode consumir cota/custo; não o execute com contexto real do
projeto sem avaliar privacidade. O texto exato depende do modelo. A resposta
contém `choices`, mensagem e metadados de uso; o Calango usa `ChatGroq` para
adaptar esse ciclo ao agente LangChain.

## APIs principais e saídas possíveis

| API | Utilização |
|---|---|
| `GroqError` | Exceção base para falhas do cliente/API. |
| `NotFoundError` | Distingue modelo ou endpoint não encontrado. |
| `Groq()` | Cliente síncrono do SDK, não criado diretamente pelo painel atual. |
| `ChatGroq(...)` | Adaptador realmente usado para entregar o modelo ao LangChain. |

O exemplo didático de `issubclass` imprime `True`. Esse resultado confirma a
relação entre tipos de exceção, não a conectividade, autenticação ou acesso a
um modelo. No fluxo real, `NotFoundError` produz orientação de configuração;
outros `GroqError` resultam em aviso controlado sem expor credenciais.

## Cliente síncrono e assíncrono

`Groq` cria o cliente síncrono; `AsyncGroq` oferece uma API assíncrona para
programas que já usam `asyncio`. `chat.completions.create` aceita o
identificador do modelo, uma lista de mensagens e parâmetros como
`temperature`, `max_tokens` e `stream`. `response.choices` contém as
alternativas retornadas; `response.usage` contém métricas quando fornecidas.

```python
from groq import Groq

cliente = Groq(api_key="chave-de-exemplo")
print(type(cliente).__name__)
```

```text
Groq
```

O exemplo só instancia um cliente e não autentica até uma operação de rede.
Na aplicação, passe a chave pelo ambiente, nunca a fixe no código.

### Criar completions e ler campos

```python
resposta = cliente.chat.completions.create(
    model="openai/gpt-oss-120b",
    messages=[{"role": "user", "content": "Defina chuva em uma frase."}],
    temperature=0,
    max_tokens=80,
)
texto = resposta.choices[0].message.content
print(type(texto).__name__)
```

Essa operação envia dados ao provedor e exige modelo habilitado, chave e
acesso de rede. A saída estrutural é `str` (ou `None` conforme resposta);
o conteúdo exato varia. Valide se `choices` existe antes de indexar em
integrações que precisam tolerar respostas vazias.

### Streaming e erros

Com `stream=True`, a resposta é um iterador de chunks e não um objeto completo
com todos os `choices` imediatamente disponíveis. A aplicação deve consumir
todos os chunks e concatenar o conteúdo. `GroqError` é a base das falhas do
SDK; subclasses podem sinalizar autenticação, limite, conexão ou modelo
inexistente. Diferencie falhas recuperáveis de erro de configuração e não
inclua corpo de requisição nem chave em logs.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Groq SDK: visão de API

Cliente direto da API Groq.

O SDK envia chat completions diretamente. O painel principal usa `ChatGroq`, mas trata exceções Groq no callback. A instância não autentica até uma chamada.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `dashboard/app.py` distingue `NotFoundError` de outros `GroqError`.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `Groq` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AsyncGroq` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `chat.completions.create` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `choices` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `usage` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `GroqError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `APIStatusError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `NotFoundError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RateLimitError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `AuthenticationError` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from groq import Groq
client=Groq(api_key="example")
print(type(client).__name__)

```

Saída esperada:

```text
Groq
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

print(version("groq-sdk"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
