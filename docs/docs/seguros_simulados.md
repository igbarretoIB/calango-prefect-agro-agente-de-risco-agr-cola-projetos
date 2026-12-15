# Cadastro e seguro climático simulado

## Finalidade e limitações

O painel gera **simulações**, não contratos ou pagamentos. Os limites de clima
são aleatórios e não representam necessidades agronômicas da cultura. A chuva
dos próximos sete dias, incluindo hoje, é uma previsão do Open-Meteo: não é
chuva já observada. O resultado deve ser revisado por profissional e não deve
ser usado como decisão real de seguro.

## Cadastro pelo Prefect

1. Configure a API Prefect (`PREFECT_API_URL`) e inicie a API climática.
2. Em **Cadastrar ou atualizar município**, escolha UF, cidade e cultura da
   lista IBGE e clique em **Cadastrar / atualizar**.
3. O fluxo `cadastrar-cidade-e-seguro` mantém as coordenadas já cadastradas ou
   consulta a malha geobr para uma cidade nova e cria a apólice simulada. Cada
   combinação de cidade e cultura recebe limites independentes:
   temperatura máxima inteira entre 30 e 45 °C, precipitação mínima inteira
   entre 5 e 10 mm e valor segurado inteiro entre R$ 2.000 e R$ 5.000.
4. Repetir a mesma combinação preserva seus valores; cadastrar outra cultura
   gera uma nova linha. A cultura pode então ser selecionada no filtro IBGE.

O SQLite em `data/calango.sqlite3` é a fonte dos dados confirmados. O arquivo
`data/carteira.csv` é exportado após o cadastro. Se a exportação falhar, o
cadastro pode já ter sido salvo: a mensagem solicita nova tentativa, sem
duplicar a apólice.

Na primeira inicialização com esta versão, a carteira original da raiz é
preservada e seus registros são importados uma vez. Seus valores segurados
originais são mantidos; limites de chuva e temperatura simulados são gerados
para substituir o uso do limite de chuva de 30 dias. A linha original fica
registrada no SQLite para auditoria. As regras novas passam a valer para essas
apólices também: a migração muda o resultado do fluxo climático. Faça backup
antes de iniciar e não utilize essa migração para contratos reais.
Os nomes de culturas da carteira original são preservados e podem diferir dos
nomes oficiais do IBGE. Nesses casos, selecione e cadastre a cultura IBGE
correspondente para consultá-la no painel; não há conversão automática.
Esse cadastro cria outra apólice simulada, que pode coexistir com a linha
legada para uma cultura equivalente. Revise possíveis duplicidades antes de
executar o processamento em lote.

## Regras

Para o limite máximo `Tmax` e mínimo `Pmin` da apólice:

| Indicador | Normal | Alerta | Crítico |
|---|---|---|---|
| Temperatura | `T ≤ 27 °C` | `27 < T ≤ Tmax` | `T > Tmax` |
| Precipitação | `P > 15 mm` | `Pmin ≤ P ≤ 15 mm` | `P < Pmin` |

O cartão atual compara **temperatura atual** e **chuva prevista acumulada dos
sete dias**. A tabela diária compara a temperatura máxima prevista e a chuva
prevista de cada dia com os mesmos limites; ausência de temperatura máxima
aparece como indisponível. A classificação geral usa o pior dos dois riscos.

| Status geral | Fator | Valor simulado |
|---|---:|---|
| Normal | 0% | zero |
| Alerta | 10% | valor segurado × 0,10 |
| Crítico | 20% | valor segurado × 0,20 |

O painel mostra a indenização apenas no resumo de hoje; os sete dias mostram
status e valores climáticos previstos. O fluxo climático também aplica a
regra em registros confirmados; falhas e temperaturas divergentes continuam
encaminhadas para revisão manual. Se a data de referência não for a data da
temperatura atual obtida na coleta, a apólice também é enviada para revisão:
temperatura de hoje não representa uma observação histórica.

O relatório PDF inclui os mesmos limites, status atuais, valor segurado e
indenização simulada, além da classificação diária de temperatura máxima e
chuva prevista. Os dados do seguro são obtidos localmente na geração do PDF;
somente o contexto climático e de produtividade é enviado à Groq.

## Conversa sobre seguro

Selecione cidade e cultura, escolha **Seguro simulado (local)** no chat e
envie uma pergunta. A resposta apresenta limites, condições atuais, status e
valores para cada cenário. O chat e o botão de relatório ficam desabilitados
quando não há registro para a combinação selecionada; o painel informa que a
base não possui essa informação. O relatório também exige dados climáticos
carregados para a seleção atual.

Essa resposta é um resumo determinístico calculado no próprio painel, não uma
chamada ao modelo Groq. Ao trocar entre os modos de conversa, o histórico é
limpo para impedir o envio das respostas de seguro ao provedor externo. Perguntas
no modo **Clima e produtividade** continuam usando Groq e, se ativado, LangSmith.
Com LangSmith ativado, a execução do seguro registra pergunta, histórico e
resposta, incluindo os valores simulados presentes no texto. Use apenas dados
fictícios e não inclua dados pessoais ou credenciais. A criação do PDF gera
outro evento operacional sem seu conteúdo.
Veja [os detalhes dos traces](bibliotecas/langsmith.md#traces-dos-tres-caminhos).
