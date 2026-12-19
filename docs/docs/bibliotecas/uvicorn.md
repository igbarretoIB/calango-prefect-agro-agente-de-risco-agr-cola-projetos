# Uvicorn

## O que é e para que serve

Uvicorn executa aplicações ASGI, como FastAPI. No projeto, serve a API
meteorológica tanto no ambiente local quanto no container.

## Funcionalidades

O argumento `modulo:objeto` identifica a aplicação; `--host` e `--port`
definem o endereço de escuta. Em um computador local prefira `127.0.0.1`.
`--reload` reinicia o processo após mudanças e serve ao desenvolvimento;
`--workers` permite mais processos para tráfego concorrente, mas deve ser
configurado considerando memória e compartilhamento de estado. Não combine
recarga automática com configuração de produção.

## Exemplo didático

Com o arquivo `exemplo.py` criado na página [FastAPI](fastapi.md):

```powershell
uvicorn exemplo:app --host 127.0.0.1 --port 8000
```

O comando mantém um processo em execução. Use outra porta se estiver ocupada e
pressione Ctrl+C ao finalizar.

## No projeto

Trecho literal de `[tool.taskipy.tasks]`, em `pyproject.toml`:

```toml
api = "uvicorn api.app:app --app-dir prefect\\prefect-workers --host 127.0.0.1 --port 8000"
```

Execute por `uv run task api` na raiz. No Docker, a escuta interna e a
publicação de portas seguem a configuração do Compose.

## Opções principais e saída

| Opção | Função |
|---|---|
| `modulo:app` | Importa o objeto ASGI a ser servido. |
| `--host` / `--port` | Define endereço de escuta e porta. |
| `--reload` | Reinicia automaticamente no desenvolvimento. |
| `--workers N` | Inicia processos de trabalho adicionais, se a aplicação permitir. |
| `--app-dir` | Acrescenta um diretório de importação ao caminho Python. |

Em sucesso, o terminal mostra uma mensagem como
`Uvicorn running on http://127.0.0.1:8000` e permanece atendendo pedidos.
No Compose do projeto, `127.0.0.1:8000` é a publicação no host; o processo
no container escuta em `0.0.0.0:8000`.

## Desenvolvimento versus container

Use loopback ao testar no próprio computador:

```powershell
uvicorn api.app:app --host 127.0.0.1 --port 8000 --reload
```

Dentro do container, o processo escuta em todas as interfaces internas:

```powershell
uvicorn api.app:app --host 0.0.0.0 --port 8000
```

Em ambos os casos, o terminal mostra o endereço de escuta e permanece ativo.
`--reload` é para desenvolvimento; a exposição ao host deve continuar
limitada pela publicação de porta do Compose.

## Executar por Python e ciclo de vida ASGI

`uvicorn.run("modulo:app", host=..., port=...)` inicia o servidor a partir de
um script. Em desenvolvimento, `reload=True` observa alterações e reinicia;
não use esse modo como substituto de worker de produção. `--log-level` controla
detalhe operacional. Uvicorn importa o módulo e executa o protocolo ASGI;
variáveis de ambiente e ciclo de vida da aplicação devem ser configurados no
ambiente em que ele roda.

```python
import uvicorn

if __name__ == "__main__":
    uvicorn.run("api.app:app", host="127.0.0.1", port=8000, reload=True)
```

O terminal informa o endereço e permanece atendendo até o processo ser
interrompido. O exemplo assume `api.app:app` importável no diretório atual;
para o caminho específico do projeto, use a task `uv run task api`.

### Escuta, portas e processos

`127.0.0.1` restringe acesso à máquina local; `0.0.0.0` escuta em todas as
interfaces do container. Publicar `127.0.0.1:8000:8000` no Compose mantém o
serviço acessível somente no loopback do host, embora o processo interno
escute em `0.0.0.0`. `--workers N` cria processos separados e não compartilha
memória local entre eles; use armazenamento externo para estado compartilhado.

Mensagens de inicialização não provam que o provedor Open-Meteo responde.
Monitore healthcheck e logs de rota, e encerre o servidor de forma controlada
para que tarefas de lifespan da aplicação possam finalizar.

## Referência ampliada das principais APIs: referência prática por biblioteca

## Uvicorn: visão de API

Servidor ASGI para FastAPI e outras aplicações ASGI.

`127.0.0.1` limita o host; `0.0.0.0` escuta interfaces internas do container. `reload` é desenvolvimento. Workers não compartilham memória local.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 O Compose executa Uvicorn na porta interna 8000 e publica loopback no host.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `run` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Config` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `Server` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `lifespan` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `host` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `port` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `reload` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `workers` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `log_level` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `proxy_headers` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `ssl` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `interface` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `access_log` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import uvicorn
print("execução ASGI:", "uvicorn.run("api.app:app", host="127.0.0.1", port=8000)")

```

Saída esperada:

```text
execução ASGI: uvicorn.run("api.app:app", host="127.0.0.1", port=8000)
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

print(version("uvicorn"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
