# Chaves de API para um novo ambiente

Cada usuário ou organização deve criar e administrar suas próprias credenciais
nos serviços oficiais. Não é necessário enviar chaves a este guia ou a outra
pessoa para configurar o Calango Agro.

| Serviço | Uso no Calango Agro | Necessidade | Onde configurar |
|---|---|---|---|
| [Groq](bibliotecas/groq.md#criar-uma-chave-de-api-groq) | Modelo de linguagem para chat de clima e produtividade e análise do relatório. | Necessária para essas funções; o modo local de seguro não a utiliza. | `GROQ_API_KEY` no ambiente do painel. |
| [LangSmith](bibliotecas/langsmith.md#criar-uma-chave-de-api-langsmith) | Rastreamento opcional das chamadas do agente. | Somente se `LANGSMITH_TRACING=true`. | `LANGSMITH_API_KEY` no ambiente do painel. |
| [OpenWeatherMap](api.md#criar-e-configurar-uma-chave-openweathermap) | Segunda temperatura para conferência da coleta Prefect. | Necessária para o pipeline climático, não para visualizar o clima do painel. | Secret Block `openweathermap-api-key` no servidor Prefect usado pelo worker. |
| Open-Meteo | Clima e previsão fornecidos à API do projeto. | O endpoint usado pelo código não recebe chave. | Nenhuma chave na configuração atual; consulte os termos do provedor. |

## 1. Criar credenciais próprias

1. Na [Groq](https://console.groq.com/keys), crie uma conta ou entre e gere
   uma chave. Siga o [passo a passo Groq](bibliotecas/groq.md#criar-uma-chave-de-api-groq).
2. Se quiser rastreamento, entre no [LangSmith](https://smith.langchain.com/settings)
   e crie uma chave com as permissões adequadas. Siga o
   [passo a passo LangSmith](bibliotecas/langsmith.md#criar-uma-chave-de-api-langsmith).
   Você pode deixar esse serviço desativado.
3. Para executar a coleta Prefect, crie uma conta no OpenWeatherMap e obtenha
   uma chave para a Current Weather API. Siga o
   [passo a passo OpenWeatherMap](api.md#criar-e-configurar-uma-chave-openweathermap).

Interfaces, disponibilidade de modelos, permissões, limites e preços podem
mudar. Consulte as condições atuais de cada provedor antes de ativar serviços
ou enviar requisições.

## 2. Configurar o painel local ou Docker

Na raiz do projeto, abra ou crie o arquivo local `.env`, sem substituir um
arquivo existente. Por exemplo, no PowerShell:

```powershell
notepad .env
```

Adicione ou edite somente as entradas necessárias. Os valores a seguir são
**marcadores**, não chaves válidas; substitua-os pelas suas credenciais no
arquivo local, sem compartilhá-lo:

```dotenv
GROQ_API_KEY=COLE_SUA_CHAVE_GROQ
LANGSMITH_TRACING=false
# Para ativar o LangSmith, configure a chave e mude o valor acima para true:
# LANGSMITH_API_KEY=COLE_SUA_CHAVE_LANGSMITH
# LANGSMITH_ENDPOINT=https://api.smith.langchain.com
# LANGSMITH_AGENT_ID=calango-agro
# LANGSMITH_AGENT_ENVIRONMENT=local
```

O projeto também aceita `GROQ_API` e `LANGSMITH_API` como nomes alternativos;
se ambos os nomes de um serviço estiverem preenchidos, o nome terminado em
`_API_KEY` tem prioridade. `GROQ_MODEL` é opcional; se definido, escolha um
modelo disponível na sua conta. O rastreamento só é ativado com
`LANGSMITH_TRACING=true` e uma chave LangSmith não vazia. O Compose usa os
valores de endpoint, agente e ambiente mostrados acima como padrão. O agente
precisa existir previamente no workspace; se executar o painel fora do
Compose, defina as duas variáveis de agente juntas. Sem elas, o destino é
`LANGSMITH_PROJECT`, que usa `calango-agro` por padrão. Para evitar conflito
do SDK em chamadas sem destino explícito, não configure variáveis de projeto
simultaneamente às variáveis de agente; veja o
[diagnóstico seguro](bibliotecas/langsmith.md#variaveis-e-diagnostico-de-destino).

O Compose do painel lê as variáveis do ambiente e do `.env` da raiz para
configurar o container; uma variável já definida no shell tem precedência.
Na execução local, o painel também carrega esse `.env`, sem sobrescrever
variáveis já existentes no processo. Se alterar o arquivo, reinicie o processo
local ou, **somente em ambiente autorizado**, recrie o container do painel:

```powershell
docker compose -f docker-compose.risco.yml up -d --no-deps dashboard
```

Recriar o serviço pode interromper usuários e solicitações em andamento.
Consulte o [guia do usuário](guia_do_usuario.md#11-painel-agroclimatico-local)
para inicialização completa e pré-requisitos.

## 3. Configurar a chave meteorológica no Prefect

Com o Prefect Server do ambiente correto disponível, crie um Block do tipo
**Secret**, com nome `openweathermap-api-key`, e insira a chave no campo
protegido. O worker deve apontar para esse mesmo servidor. O procedimento está
detalhado no [guia OpenWeatherMap](api.md#criar-e-configurar-uma-chave-openweathermap).
O `.env` do painel não substitui esse Block.

## 4. Conferir sem expor segredos

- **Groq:** com uma cidade e cultura cadastradas, use o chat de clima com uma
  pergunta de teste sem dados pessoais. Uma resposta verifica aquela chamada;
  confira disponibilidade e custos no provedor.
- **LangSmith:** se ativado, use uma pergunta de teste sem dados sensíveis e
  confira se o rastro apareceu no agente e ambiente ou projeto configurado.
  A resposta da Groq não garante a entrega do trace. Quando desativado, esse
  envio não é necessário.
- **OpenWeatherMap:** em um ambiente Prefect isolado e autorizado, acompanhe
  uma coleta de teste e o estado das tasks. Ela consulta provedores, pode
  gravar snapshots e disparar uma Automation; não é uma verificação somente de
  leitura. Um `401` pode indicar chave inválida, inativa ou acesso insuficiente;
  confira conta, ativação, produto e logs sem expor a URL da requisição.

## 5. Segurança e privacidade

- Não cole chaves em código, capturas, conversas, logs ou commits. O `.env`
  está no `.gitignore` e no `.dockerignore`, mas isso não protege cópias,
  arquivos já rastreados ou acessos indevidos à máquina.
- Restrinja acesso ao arquivo local e ao servidor Prefect. Um Secret Block não
  substitui controle de acesso e proteção do armazenamento do servidor.
- Em caso de exposição, revogue ou rotacione a chave no provedor e atualize a
  configuração local ou o Block. Não imprima URLs OpenWeatherMap, pois
  `appid` contém a credencial.
- Chat climático e relatório enviam pergunta ou instrução e contexto agregado
  à Groq. Se LangSmith estiver ativo, traces podem incluir entradas, saídas e
  erros. Não envie dados pessoais, de apólices ou credenciais; avalie
  privacidade, retenção, permissões e custos de cada serviço.
