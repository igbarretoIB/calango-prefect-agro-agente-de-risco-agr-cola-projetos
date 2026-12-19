# LangSmith

## O que é e para que serve

LangSmith é um serviço de rastreamento e análise de aplicações com modelos de
linguagem. No Calango, seu uso é opcional e desativado por padrão.

## Como funciona no Calango Agro

O agente é executado pelo LangChain e acessa a Groq. Quando o rastreamento é
ativado, o LangSmith recebe informações das etapas da chamada, como entradas,
saídas, ferramentas, tempos e erros; essas etapas formam um *trace*. Isso
ajuda a investigar comportamento e falhas, mas não melhora nem valida
automaticamente a resposta. Consulte os
[conceitos oficiais de observabilidade](https://docs.langchain.com/langsmith/observability-concepts).

Rastros podem conter perguntas, histórico e contexto enviado ao agente.
Antes de habilitar o serviço, avalie privacidade, retenção, permissões e
custos, e não inclua dados pessoais, apólices ou segredos nas perguntas.

## Criar uma chave de API LangSmith

1. Acesse o [LangSmith](https://smith.langchain.com/), crie uma conta ou entre
   e escolha a organização e o workspace apropriados.
2. Abra [Settings → API Keys](https://smith.langchain.com/settings).
   Crie uma chave adequada ao uso e às permissões da organização: a
   documentação oficial distingue tokens pessoais, chaves de serviço e
   chaves restritas a rastreamento. Para serviços, prefira permissões
   mínimas e confirme os requisitos do workspace.
3. Configure descrição, escopo e validade conforme as opções disponíveis;
   clique em **Create API Key** e copie o valor mostrado para armazenamento
   seguro. A documentação informa que a chave é exibida apenas na criação.
4. No workspace correto, confira se existe um agente com identificador exato
   `calango-agro`. Caso não exista, use **+ Agent → Connect → Connect an
   existing agent**, informe nome e ID e escolha **Connect agent**. O nome
   exibido e o identificador são campos distintos. A criação requer permissão
   apropriada; consulte a [documentação oficial](https://docs.langchain.com/langsmith/create-an-agent).
5. Configure `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true`,
   `LANGSMITH_ENDPOINT`, `LANGSMITH_AGENT_ID` e `LANGSMITH_AGENT_ENVIRONMENT`
   no ambiente do painel. Veja o
   [exemplo de configuração](../chaves_api.md#2-configurar-o-painel-local-ou-docker).
   O Compose fornece por padrão o endpoint dos EUA, o ID `calango-agro` e o
   ambiente `local`. O projeto também aceita `LANGSMITH_API` como alternativa
   à chave. Confira se a região e o workspace correspondem à sua conta.
6. Aplique a configuração, faça uma pergunta de teste sem dados sensíveis e
   procure o trace no agente e ambiente configurados. Uma resposta do agente não
   garante que o trace foi recebido.

Para desligar, use `LANGSMITH_TRACING=false` e aplique a configuração ao
painel. A desativação não apaga traces já enviados. O
[guia oficial de contas e chaves](https://docs.langchain.com/langsmith/create-account-api-key)
detalha tipos de credencial, permissões e criação.

## Variáveis e diagnóstico de destino

| Variável | Finalidade |
|---|---|
| `LANGSMITH_TRACING` | `true` habilita o rastreamento no painel; `false` o desabilita. |
| `LANGSMITH_API_KEY` | Chave de API; o painel também aceita `LANGSMITH_API`. Nunca imprima ou compartilhe o valor. |
| `LANGSMITH_ENDPOINT` | Endpoint da região, por exemplo `https://api.smith.langchain.com` para os EUA. |
| `LANGSMITH_AGENT_ID` | Identificador do agente, por exemplo `calango-agro`. |
| `LANGSMITH_AGENT_ENVIRONMENT` | Ambiente do agente, por exemplo `local`, normalizado pelo SDK para `LOCAL`. |
| `LANGSMITH_PROJECT` | Projeto alternativo na execução local sem destino de agente; padrão do painel: `calango-agro`. |

O SDK pode alertar que não sabe qual destino usar quando agente e projeto
estão configurados simultaneamente e a chamada não especifica o destino.
Por exemplo:

```text
The address from LANGSMITH_AGENT_ID and LANGSMITH_AGENT_ENVIRONMENT
and a configured project ('calango-agro') are both set in the environment,
so calls that name no destination in code are not traced.
Unset one of them.
```

Para usar o agente, mantenha ID e ambiente e remova do `.env` e do processo
as variáveis de projeto preenchidas: `LANGSMITH_PROJECT`, `LANGCHAIN_PROJECT`
e `LANGCHAIN_SESSION`. Alternativamente, para usar projeto, remova as duas
variáveis de agente. O painel define o endereço explicitamente, portanto essa
mensagem não prova, por si só, que as chamadas do painel deixaram de rastrear.
O Compose não passa `LANGSMITH_PROJECT` ao container e fornece os padrões de
agente; o `.env` e o shell usados pelos scripts locais são independentes.

Para verificar **apenas a presença**, sem mostrar valores ou chaves:

```powershell
$nomes = 'LANGSMITH_PROJECT', 'LANGCHAIN_PROJECT', 'LANGCHAIN_SESSION'
foreach ($nome in $nomes) {
    "{0}: {1}" -f $nome, [bool][Environment]::GetEnvironmentVariable($nome, 'Process')
}
foreach ($nome in $nomes) {
    "{0} no .env: {1}" -f $nome, [bool](Select-String -Path .env -Pattern "^\s*(?:export\s+)?$nome\s*=")
}
```

Uma linha vazia também aparece como presente no arquivo; verifique-a
privadamente. Não envie a saída de `Get-ChildItem Env:LANGSMITH*`, pois pode
conter credenciais. Para remover uma variável da sessão atual do PowerShell,
use `Remove-Item Env:LANGSMITH_PROJECT -ErrorAction SilentlyContinue` e
repita para os outros nomes, se necessário. Isso não altera o `.env`, outras
sessões nem a configuração persistente do Windows. Edite o `.env` localmente
sem compartilhar seu conteúdo.

Os dois scripts oferecem diagnóstico local, sem cliente ou chamada de rede:

```powershell
uv run python scripts/test_agent.py --diagnostico
uv run python scripts/test_langsmith_connection.py --diagnostico
```

Eles carregam o `.env` com `override=True`, mostram `TRACING`, ID, ambiente,
presença da chave e o endereço normalizado, e sinalizam destinos conflitantes.
Essa verificação não testa autenticação nem comprova entrega de traces.
Sem `--diagnostico`, os scripts acessam o LangSmith: o primeiro força o
rastreamento e envia um trace ao agente; o segundo lista projetos e envia um
trace ao projeto explícito. Avalie privacidade e custos antes de executá-los.
Mesmo após `flush()`, confirme o trace no workspace, destino e ambiente
corretos; a execução da função não comprova persistência.

## Funcionalidades

`Client` configura o serviço e `tracing_context` define destino, tags e
ativação do rastreamento. Um trace pode conter perguntas, dados e respostas.

## Exemplo didático sem envio

```python
from langsmith import tracing_context

with tracing_context(enabled=False):
    resultado = 2 + 2
print(resultado)
```

O contexto está explicitamente desativado; o exemplo não envia traces.

## No projeto

Trecho de `agente/chat.py`:

```python
with tracing_context(
    enabled=rastreamento_ativo,
    project_name=projeto if destino is None else None,
    address=destino,
    tags=["calango-agro", origem],
    client=client,
):
```

O bloco envolve a chamada real do agente. Só habilite `LANGSMITH_TRACING=true`
com chave configurada após avaliar privacidade, custos e envio externo.

### Traces dos três caminhos

Todos usam o mesmo agente e ambiente configurados, com nomes distintos:

| Trace | Operação | Conteúdo registrado |
|---|---|---|
| `calango-agro-chat` | Clima e produtividade com LangChain/Groq. | Pergunta, histórico, contexto, ferramenta, resposta e possíveis erros. |
| `calango-agro-relatorio` | Análise LangChain/Groq usada no relatório. | Instrução, contexto, ferramenta, resposta e possíveis erros. |
| `calango-agro-seguro` | Conversa e cálculo local do seguro simulado. | Pergunta, histórico e resposta, incluindo cidade, clima, limites e valores simulados; falha genérica. |
| `calango-agro-pdf` | Geração local do documento PDF após a análise. | Nome, tags, horário, duração e sucesso ou falha genérica; sem conteúdo do PDF, análise, gráficos ou apólice. |

Use apenas dados fictícios na conversa de seguro quando o rastreamento estiver
ativo; não inclua dados pessoais, apólices reais ou credenciais. O dicionário
da apólice não é enviado como entrada separada, mas seus valores aparecem na
resposta registrada. Seguro e PDF não são agentes de linguagem: o trace cobre a execução local das
respectivas funções. Falhas anteriores a elas, como uma validação do painel,
não geram esses traces. O trace da análise do relatório é separado do trace da
geração do PDF. As mensagens originais de exceção não são enviadas nos novos
traces locais; uma falha aparece apenas como `Falha na operação.`. O serviço
continua recebendo metadados de conexão necessários à operação.

Com `LANGSMITH_TRACING=false`, nenhum desses eventos locais é criado. Uma
configuração inválida é informada ao usuário. Confirme a chegada dos traces
no workspace e ambiente selecionados: testes locais com mocks e chamadas
bem-sucedidas não comprovam a persistência remota.

## Guia ilustrado: Tracing e Monitoring

As capturas abaixo foram fornecidas como exemplos de execução com dados
fictícios. São registros de momentos diferentes: contagens, conteúdo e
horários podem variar. A identidade da conta foi ocultada onde aparecia.

### Tracing: investigar uma execução

**Tracing** apresenta as execuções individuais e suas etapas. No LangSmith,
abra o agente `calango-agro`, selecione o ambiente **Local** e acesse
**Tracing**. Ajuste o período, filtre por nome ou status e clique em uma
execução para consultar detalhes.

![Lista de traces do Calango Agro no ambiente Local](../assets/langsmith/01-traces.png)

Na lista, o indicador verde aponta uma execução concluída sem erro registrado.
Isso não garante que o conteúdo esteja correto. **Input** e **Output** mostram
os dados registrados; a árvore do trace mostra as etapas e suas durações.

#### Teste de conexão ao agente

![Detalhes do trace de teste de endereço do agente](../assets/langsmith/02-teste-agente.png)

`calango-agent-address-test` é um teste separado: a imagem mostra saída de
sucesso e nenhuma entrada. Sua presença confirma esse registro no destino
exibido, mas não testa as demais funções do painel.

#### Análise do relatório

![Trace da análise do relatório e chamada do modelo](../assets/langsmith/03-relatorio.png)

Em `calango-agro-relatorio`, examine a instrução em **Input**, a análise em
**Output** e a chamada do modelo na árvore. A duração ajuda a investigar
lentidão; a análise ainda exige revisão humana.

#### Geração do PDF

![Trace operacional da geração do PDF](../assets/langsmith/04-pdf.png)

`calango-agro-pdf` registra a geração do documento separadamente da análise.
**No inputs** e **No outputs** são esperados nesse trace operacional: o
conteúdo do PDF não é enviado nele.

#### Conversa de clima e produtividade

![Trace do chat de clima e produtividade e detalhes da chamada do modelo](../assets/langsmith/04a-chat.png)

Em `calango-agro-chat`, **Input** mostra a pergunta e **Output** apresenta a
resposta. A árvore mostra a chamada `ChatGroq`, sua duração e, quando
disponíveis, tokens e custo estimado. Os valores da captura são exemplos e o
custo exibido pode diferir da cobrança do provedor. A média histórica citada
na resposta não é uma previsão municipal de produtividade.

#### Conversa de seguro

![Trace da pergunta e resposta de seguro simulado](../assets/langsmith/05-seguro.png)

`calango-agro-seguro` mostra pergunta, histórico e resposta com valores
simulados. A lista geral acima foi capturada antes dessa inclusão; o detalhe
ilustra uma execução posterior. Use somente dados fictícios e não inclua
segredos ou dados pessoais.

### Monitoring: acompanhar tendências

**Monitoring** agrega métricas das execuções ao longo do tempo. Abra
**Monitoring → Analytics**, selecione **Local** e o período desejado.

![Métricas de Monitoring do LangSmith](../assets/langsmith/06-monitoring.png)

- **Trace Count:** quantidade de traces no período, separados por resultado.
- **Trace Latency:** duração das execuções; P50 é a mediana e P99 indica o
  percentil 99, útil para observar execuções mais lentas.
- **Trace Error Rate:** proporção de traces com erro registrado no intervalo.

Mudanças nos gráficos ajudam a identificar tendências; abra os traces
individuais para investigar. Métricas vazias ou um indicador de sucesso não
comprovam qualidade das respostas nem ausência de problemas fora do período
ou ambiente selecionado.

## APIs principais e saídas

| API | Para que serve |
|---|---|
| `Client(...)` | Configura o cliente que envia traces ao destino autorizado. |
| `tracing_context(...)` | Ativa/desativa e propaga projeto, agente, tags e cliente no escopo. |
| `RunTree(...)` | Cria um trace manual para uma operação que não é chamada LangChain. |
| `run.post()` | Cria o trace remoto. |
| `run.end(error=...)` | Fecha o intervalo e marca sucesso ou falha. |
| `run.patch()` | Envia a atualização final do trace. |
| `@traceable` / `get_tracing_context()` | Utilizados nos testes de integração e contexto. |

O exemplo didático com `tracing_context(enabled=False)` imprime `4` e não
envia dados. Com tracing ativo, a saída é um trace no destino configurado,
com tempos e campos enviados pela aplicação; o serviço remoto não corrige nem
avalia automaticamente a qualidade da resposta. O `RunTree` do projeto está
encapsulado em `rastrear_operacao`, que evita criar traces quando o recurso
está desativado.

## Referência ampliada das principais APIs: referência prática por biblioteca

## LangSmith: visão de API

Rastreia, inspecciona e monitora traces de aplicações LangChain.

Rastreamento desativado por padrão no projeto. Tracing registra input/output/tool/erro, que podem conter dados sensíveis. ID e ambiente de agente devem apontar ao mesmo destino.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `agente/chat.py` aplica tracing por agente, tags e execução separada de chat/relatório/PDF.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `tracing_context` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Client` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `traceable` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RunTree` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `RunEvaluator` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_tracing_context` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `project_name` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `address` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `tags` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `metadata` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `post` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `patch` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `end` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `list_runs` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from langsmith import tracing_context
with tracing_context(enabled=False):
 value=2+2
print(value)

```

Saída esperada:

```text
4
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

print(version("langsmith"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
