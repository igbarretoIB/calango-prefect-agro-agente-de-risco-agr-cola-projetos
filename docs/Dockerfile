# Imagem enxuta de Python que hospeda o servidor local do MkDocs.
FROM python:3.12-slim

# Mantém dependências e conteúdo do site dentro de um diretório conhecido.
WORKDIR /docs

# Instala o tema Material e as extensões requeridas pela documentação.
COPY docs/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia a configuração, páginas, imagens e recursos estáticos do MkDocs.
COPY docs/ .

# Inclui os módulos de produção e testes para a referência gerada das docstrings.
COPY prefect/prefect-workers/api/ ./prefect/prefect-workers/api/
COPY prefect/prefect-workers/flows/ ./prefect/prefect-workers/flows/
COPY prefect/prefect-workers/tests/ ./prefect/prefect-workers/tests/
COPY prefect/prefect-workers/deploy.py ./prefect/prefect-workers/deploy.py
COPY pdf/ ./pdf/
COPY src/ ./src/
COPY scripts/ ./scripts/
COPY dashboard/ ./dashboard/
COPY agente/ ./agente/

# Mantém módulos auxiliares disponíveis ao leitor Python do mkdocstrings.
COPY docs/app.py ./docs/app.py
COPY docs/serve_docs.py ./docs/serve_docs.py

# Porta interna do servidor; o Compose publica essa porta no host como 8001.
EXPOSE 8000

# Disponibiliza o site para acesso a partir do host e da rede do container.
CMD ["mkdocs", "serve", "--dev-addr=0.0.0.0:8000"]
