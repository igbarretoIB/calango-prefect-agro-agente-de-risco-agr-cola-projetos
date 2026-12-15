# Guia ilustrado da interface Prefect

Este guia complementa as etapas de instalação e operação do
[guia do usuário](guia_do_usuario.md). Ele apresenta a interface do Prefect
Server 3.7.6 e os caminhos para acompanhar os fluxos do Calango Agro.
Os nomes dos botões e a disposição das telas podem variar entre versões.

!!! warning "Imagens de demonstração"
    Todas as imagens foram capturadas em um servidor **isolado**, com banco
    SQLite temporário, fluxos, logs, nomes, horários, configurações e dados
    fictícios. A falha exibida foi provocada intencionalmente. Elas não
    comprovam a situação do servidor real, nem a consulta a APIs externas ou
    pagamentos. Na arquitetura do projeto, o Prefect Server usa PostgreSQL.

!!! danger "Antes de executar ou alterar"
    **Run**, **Retry**, alterações em agendas, automações, filas e workers podem
    iniciar processos, consultar provedores e gravar dados. Execute essas ações
    somente em ambiente autorizado. Não compartilhe chaves, valores de Secret
    Blocks, parâmetros sensíveis ou logs que possam conter dados privados.

## 1. Abrir o Prefect e entender o painel

1. Inicie o servidor e os demais serviços seguindo as seções 2 a 5 do
   [guia do usuário](guia_do_usuario.md).
2. No ambiente local do projeto, acesse
   [http://localhost:4200](http://localhost:4200).
3. Use o menu lateral para navegar. Em telas estreitas, abra-o pelo ícone de
   menu. Em **Dashboard**, observe os indicadores e a distribuição de estados;
   ajuste o período se necessário.

![Painel inicial do Prefect demonstrativo](assets/prefect/01-dashboard.png)

Um **flow** define o processo; uma **flow run** é uma execução específica.
Uma **task** é uma etapa, e uma **task run** é a execução dessa etapa.
Contadores e horários das figuras são apenas exemplos.

## 2. Examinar os flows

1. Clique em **Flows** para listar os fluxos conhecidos pelo servidor.
2. Procure `coletar-dados-climaticos` e abra seu nome.
3. Consulte as execuções e deployments associados. Volte por **Flows** para
   examinar outros fluxos.

![Lista de flows no Prefect demonstrativo](assets/prefect/02-flows.png)

![Detalhes de um flow de coleta demonstrativo](assets/prefect/03-flow-detalhe.png)

No projeto, os deployments do pipeline climático são registrados por
`prefect\prefect-workers\deploy.py`. Cadastro e relatório também usam flows no
painel, mas isso não significa que tenham deployments registrados no servidor.
Os flows de cadastro e relatório nas imagens foram criados apenas para
ilustração.

## 3. Acompanhar execuções e tarefas

1. Abra **Runs** e escolha o período em **Date Range**.
2. Filtre por estado, flow, deployment, pool ou tags, conforme necessário.
3. Na aba **Flow runs**, selecione o nome de uma execução para ver seus
   detalhes. **Completed** indica conclusão; **Failed**, falha;
   **Scheduled**, agendamento; **Running**, execução em andamento.

![Lista de execuções de flows, incluindo conclusão e falha fictícia](assets/prefect/04-runs.png)

Na aba **Task runs**, examine as execuções individuais das etapas. Abra uma
tarefa quando precisar investigar seu estado e seus logs.

![Lista de execuções de tarefas](assets/prefect/05-task-runs.png)

Na página de uma flow run, o cabeçalho reúne estado, horário, duração, flow,
deployment, pool e fila quando associados. O gráfico apresenta as tarefas e
suas dependências; barras sobrepostas podem indicar execução paralela.

### Logs e tarefas da execução

1. Em **Logs**, leia as mensagens em ordem e procure erros ou avisos. Use os
   controles de nível e ordenação para facilitar a investigação.
2. Em **Task Runs**, abra a tarefa que falhou ou demorou mais.
3. Compare a mensagem com o estado final da flow run. Não copie dados sensíveis
   para chamados ou capturas.

![Logs de uma execução fictícia concluída](assets/prefect/06-run-logs.png)

![Tarefas vinculadas a uma execução de coleta](assets/prefect/07-run-tarefas.png)

### Artefatos, detalhes e parâmetros

**Artifacts** reúne artefatos criados explicitamente por flows ou tasks.
O cartão Markdown da figura foi criado para este exemplo: sua presença não é
garantida nas execuções reais. Os snapshots do pipeline do projeto ficam no
volume Docker descrito no [guia do usuário](guia_do_usuario.md#9-consultar-os-resultados-e-encerrar).

![Artefato Markdown fictício associado a uma tarefa](assets/prefect/08-run-artefatos.png)

Em **Details**, confira identificador, tags, estado e configuração de
retentativas. Em **Parameters**, consulte as entradas recebidas; **Subflow
Runs** e **Job Variables** mostram, quando aplicável, subfluxos e variáveis
do trabalho.

![Detalhes e configuração da execução](assets/prefect/09-run-detalhes.png)

### Investigar falhas

1. Filtre **Runs** por **Failed** e abra a execução.
2. Examine **Logs** e **Task Runs** para identificar a etapa e a mensagem.
3. Corrija a causa e avalie as consequências antes de usar **Retry**. Repetir
   uma execução pode repetir chamadas e gravações.

![Execução de teste com falha proposital](assets/prefect/10-falha.png)

Esta falha foi gerada de propósito na demonstração e não é uma falha
observada no servidor do projeto.

## 4. Deployments e agendas

Um **deployment** é uma configuração registrada para iniciar um flow,
incluindo parâmetros, destino e, opcionalmente, agenda.

1. Abra **Deployments** e selecione `coleta-climatica-diaria`.
2. Confira o flow, o work pool, a fila, o estado e a agenda na lateral.
3. Em **Runs** e **Upcoming**, acompanhe as execuções anteriores e previstas;
   em **Parameters** e **Configuration**, confira as entradas e a configuração.
4. Em ambiente seguro, **Run** permite iniciar uma execução; confira as opções
   e os parâmetros exibidos antes de confirmar.

![Lista de deployments de demonstração](assets/prefect/11-deployments.png)

![Detalhes de deployment, próxima execução e agenda](assets/prefect/12-deployment-detalhe.png)

No código do projeto, a coleta usa cron `0 6 * * *`, às 06:00 em
`America/Sao_Paulo`; `processar-indenizacoes` não possui agenda própria. A
imagem mostra uma agenda demonstrativa com o mesmo horário, não prova que a
agenda real esteja ativa. Criar, pausar ou editar agendas altera o servidor.

## 5. Work pools, filas e workers

Um **work pool** agrupa a infraestrutura que executa trabalhos. A **work
queue** organiza as execuções destinadas ao pool; um **worker** consulta o
pool e inicia trabalhos elegíveis.

1. Abra **Work Pools** e selecione `encontro-05`.
2. Na aba **Workers**, verifique o estado **Online** e o horário de
   **Last Seen**. A figura exibe três workers fictícios.
3. Em **Work Queues**, confira a fila `default`, prioridade e estado.
4. Abra a fila para examinar seus detalhes. A aba **Deployments** relaciona os
   deployments vinculados ao pool; **Runs** mostra as execuções.

![Lista de pools disponíveis](assets/prefect/13-work-pools.png)

![Três workers fictícios online no pool de demonstração](assets/prefect/14-workers.png)

![Fila default do pool demonstrativo](assets/prefect/15-filas.png)

![Detalhes da fila default](assets/prefect/16-fila-detalhe.png)

**Ready** e **Online** são observações do momento, não garantias futuras.
Workers indisponíveis, fila pausada ou limite atingido podem atrasar tarefas.
Na instalação do projeto, workers são serviços Docker; a escala deve ser
alterada apenas em ambiente autorizado. Veja
[testes operacionais](operacao_testes.md) para os comandos e suas precauções.

## 6. Automations e eventos

Uma **Automation** associa um gatilho a uma ação.

1. Abra **Automations** e selecione a automação de processamento após a coleta.
2. Examine **Trigger** e **Action**, além dos parâmetros quando exibidos.
3. Abra **Event Feed** para investigar eventos e sua sequência. Use os filtros
   da tela para restringir o período ou o tipo.
4. Compare os eventos com as runs da coleta e do processamento em **Runs**.

![Lista de automações fictícias](assets/prefect/17-automations.png)

![Detalhe da automação fictícia e ação de executar deployment](assets/prefect/18-automation-detalhe.png)

![Feed de eventos do servidor isolado](assets/prefect/19-eventos.png)

Na figura, a interface resume o gatilho como **A custom trigger**. A
configuração real em `deploy.py` espera o evento
`prefect.flow-run.Completed` relacionado ao flow
`coletar-dados-climaticos` e inicia o deployment
`processar-indenizacoes`, passando a referência do início da coleta. Não
confunda a configuração demonstrativa com a real; confira o código e a
automação efetivamente registrada. Editar ou ativar uma automação pode
disparar trabalho.

## 7. Blocks e Variables

**Blocks** armazenam configurações reutilizáveis. Na instalação real, o Secret
Block `openweathermap-api-key` guarda a chave usada pelo pipeline climático.
Siga a seção 6 do [guia do usuário](guia_do_usuario.md#6-criar-o-secret-block)
para criá-lo com sua própria chave.

![Lista de blocks no ambiente demonstrativo](assets/prefect/20-blocks.png)

O block `exemplo-openweathermap` da imagem é fictício e não deve substituir o
nome necessário no projeto. Mesmo quando um campo aparece mascarado, não
revele, copie ou fotografe valores reais.

**Variables** são valores nomeados de configuração. Abra a página para
consultá-los; só crie ou altere valores se sua aplicação realmente os usa.
Não utilize variables comuns para armazenar senhas.

![Variável não sensível criada apenas para demonstração](assets/prefect/21-variables.png)

`unidade_exemplo=celsius` não é configuração exigida pelo Calango Agro.

## 8. Concorrência e configurações

Em **Concurrency**, consulte limites globais existentes e sua utilização.
Limites ajudam a controlar acesso simultâneo a recursos compartilhados; sua
alteração pode bloquear ou atrasar trabalho. A tela vazia da demonstração não
representa uma medição de capacidade do projeto.

![Tela de limites de concorrência da demonstração](assets/prefect/22-concurrency.png)

Em **Settings**, consulte versão, tema e configurações apresentadas pelo
servidor. A imagem mostra apenas as configurações da instância isolada,
incluindo valores nulos; não as copie como configuração de produção. Trate
essa tela como potencialmente sensível no ambiente real.

![Configurações do servidor Prefect isolado](assets/prefect/23-settings.png)

## 9. Checklist de acompanhamento

1. Confirme servidor e workers no ambiente autorizado.
2. Verifique pool, fila, deployment, agenda e timezone.
3. Abra a run da coleta e confira estados, logs e tarefas.
4. Após uma coleta concluída, verifique a run de processamento e a Automation.
5. Se houver falha, investigue antes de repetir. Confirme os snapshots
   persistidos conforme o [guia do usuário](guia_do_usuario.md#9-consultar-os-resultados-e-encerrar).
6. Para entrega, obtenha evidências no seu próprio ambiente, sem credenciais.

Para conceitos e detalhes dos módulos, consulte também
[Prefect: conceitos e módulos](prefect.md).
