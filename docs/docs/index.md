# Calango Agro: clima e produtividade

## Problema e solução

Uma análise agrícola depende de informações climáticas atuais, previsões e
referências históricas dispersas. A coleta manual por município dificulta a
comparação, o acompanhamento de falhas e a reprodução das análises.

O Calango Agro reúne um **painel local de análise agroclimática**, um agente
LangChain/Groq e a infraestrutura de coleta climática. O painel combina clima
recente e previsão do Open-Meteo com
referências históricas de clima e rendimento agrícola estadual. O Prefect
orquestra cadastro e geração de relatórios e, separadamente, os fluxos de
coleta e processamento de apólices.

## O que está disponível

- Cadastro de municípios, seleção de cultura, indicadores, gráficos e mapas.
- Assistente para perguntas sobre o recorte selecionado e geração de relatório
  PDF mediante solicitação do usuário.
- API climática FastAPI e pipeline Prefect, com seus próprios
  snapshots e regras de análise de apólices.

O painel e o pipeline apresentam [simulações de seguro](seguros_simulados.md)
com limites gerados aleatoriamente. Não são contratos, decisões de pagamento,
laudos, diagnósticos agronômicos ou previsões municipais de produtividade.

## Por onde começar

1. [Guia do usuário](guia_do_usuario.md): instalação, cadastro e operação.
2. [Bibliotecas e ferramentas](bibliotecas.md): dependências e suas funções.
3. [Componentes e fluxo de dados](componentes.md): módulos, base e integrações.
4. [Bases climáticas e IBGE](bases_de_dados.md): procedência, transformação e importação.
5. [Código e docstrings](codigo.md): referência extraída do código-fonte.
6. [Arquitetura](arquitetura.md), [APIs](api.md) e [flows](flows.md): detalhes
   da infraestrutura compartilhada e do pipeline climático.
7. [Roteiro de testes operacionais](operacao_testes.md): saúde do Docker,
   concorrência, escala, resiliência e falhas em ambiente controlado.
8. [Testes](testes.md) e [evidências](evidencias.md): suíte e resultados observados.

Os registros incrementais de construção estão na pasta `docs` do projeto,
em arquivos numerados `.txt`. Resultados anteriores não substituem uma nova
execução dos testes.
