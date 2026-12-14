# Calango Agro: clima e produtividade

O Calango Agro reúne um **painel local de análise agroclimática**, um agente
LangChain/Groq e a infraestrutura de coleta climática desenvolvida no projeto
anterior. O painel combina clima recente e previsão do Open-Meteo com
referências históricas de clima e rendimento agrícola estadual.

## O que está disponível

- Cadastro de municípios, seleção de cultura, indicadores, gráficos e mapas.
- Assistente para perguntas sobre o recorte selecionado e geração de relatório
  PDF mediante solicitação do usuário.
- API climática FastAPI e pipeline Prefect anterior, com seus próprios
  snapshots e regras de análise de apólices.

O painel **não executa as regras de indenização** do pipeline anterior. As
comparações são exploratórias: não representam laudo, diagnóstico agronômico,
decisão de seguro ou previsão municipal de produtividade.

## Por onde começar

1. [Guia do usuário](guia_do_usuario.md): instalação, cadastro e operação.
2. [Bibliotecas e ferramentas](bibliotecas.md): dependências e suas funções.
3. [Componentes e fluxo de dados](componentes.md): módulos, base e integrações.
4. [Código e docstrings](codigo.md): referência extraída do código-fonte.
5. [Arquitetura](arquitetura.md), [APIs](api.md) e [flows](flows.md): detalhes
   da infraestrutura compartilhada e do pipeline anterior.
6. [Testes](testes.md) e [evidências](evidencias.md): comandos e resultados.

Os registros incrementais de construção estão na pasta `docs` do projeto,
em arquivos numerados `.txt`. As capturas e os resultados históricos estão em
[evidências](evidencias.md); eles não substituem uma nova execução dos testes.
