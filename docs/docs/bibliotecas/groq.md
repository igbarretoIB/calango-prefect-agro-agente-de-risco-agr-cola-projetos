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
