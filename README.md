# Calango Agro

Painel local de clima e produtividade agrícola, com mapas, agente LangChain/Groq
e relatório PDF. O projeto aproveita a API e o pipeline Prefect da versão
anterior, mantendo o painel e suas referências separados das decisões de apólices.

## Requisitos

- Python 3.12 e [uv](https://docs.astral.sh/uv/).
- Docker Desktop e Compose v2 para execução em containers.
- Acesso à internet para dados meteorológicos, mapas e malhas municipais.
- Chave Groq para o agente e o relatório; o relatório também requer Prefect.

## Início rápido

No PowerShell, na raiz do projeto:

```powershell
uv sync
uv run task dataset
docker compose -f docker-compose.risco.yml up -d --build --wait
```

Abra [o painel local](http://127.0.0.1:8051). A importação reconstrói as
tabelas analíticas a partir do CSV climático e das planilhas de 2023 a 2025,
preservando a tabela de cadastro. Consulte o guia antes de reimportar dados.
Não exponha o painel à internet: ele não possui autenticação.

Para usar o agente, configure `GROQ_API_KEY` ou `GROQ_API` no `.env` local;
`GROQ_MODEL` é opcional. Nunca publique a chave. Ao gerar um relatório, o
Prefect também deve estar acessível. Para criar e configurar suas próprias
chaves Groq, LangSmith e OpenWeatherMap, consulte
[Chaves de API](docs/docs/chaves_api.md).

## Documentação e testes

- [Documentação MkDocs: início](docs/docs/index.md)
- [Guia do usuário](docs/docs/guia_do_usuario.md)
- [Bibliotecas e ferramentas](docs/docs/bibliotecas.md)
- [Componentes e fluxo de dados](docs/docs/componentes.md)
- [Bases climáticas e IBGE](docs/docs/bases_de_dados.md)
- [Referência do código](docs/docs/codigo.md)
- [Testes operacionais: Docker, concorrência, escala e falhas](docs/docs/operacao_testes.md)
- Registros de construção: arquivos numerados em `docs/`.

Para servir o site pelo Compose:

```powershell
docker compose -f prefect\prefect-workers\docker-compose.worker.yml up -d --build docs
```

Abra [a documentação local](http://127.0.0.1:8001). Para os testes e o
relatório de cobertura, use `uv run task coverage-headless`; para o linter,
`uv run task lint`. Veja os pré-requisitos do navegador e outros comandos no
[guia](docs/docs/guia_do_usuario.md).

O serviço `docs` copia as páginas na imagem: após editar a documentação,
reconstrua-o com o comando acima em um ambiente autorizado. Uma instância já
em execução não recebe automaticamente as alterações dos arquivos locais.

## Limitações

As comparações são exploratórias e a produtividade é uma referência
estadual histórica, não previsão municipal. Respostas de IA exigem revisão
humana e não constituem diagnóstico agronômico, laudo ou decisão de seguro.
