# python-dotenv

## O que é e para que serve

python-dotenv lê variáveis de um arquivo `.env` para o ambiente do processo.
Ele facilita a configuração local, mas não é um cofre de segredos.

## Funcionalidades

`load_dotenv` lê um arquivo; `override=False` preserva valores já definidos
no ambiente. Os valores ficam acessíveis por `os.environ`.
`find_dotenv` pode localizar um arquivo nos diretórios ancestrais, enquanto
`dotenv_values` lê pares de chave/valor sem alterar o ambiente do processo.
Prefira passar o caminho explicitamente em ferramentas de produção para não
carregar acidentalmente uma configuração de outro diretório.

## Exemplo didático

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(".env"), override=False)
print("Modelo configurado:", bool(os.environ.get("GROQ_MODEL")))
```

O exemplo imprime apenas presença, nunca o conteúdo de credenciais. Crie o
arquivo somente em ambiente local protegido e não o envie ao Git.

## No projeto

Trecho de `main`, em `dashboard/app.py`:

```python
load_dotenv(ROOT / ".env", override=False)
database = Path(os.environ.get("CALANGO_DB", str(DATABASE)))
```

`load_dotenv` lê o arquivo local sem sobrescrever variáveis já configuradas
pelo shell ou container. Em seguida, o caminho da base pode ser definido por
`CALANGO_DB`, com `DATABASE` como padrão. O Compose também injeta configuração
ao container; não registre nem publique valores de variáveis secretas.

É possível verificar uma configuração obrigatória sem exibir seu conteúdo:

```python
api_key = os.environ.get("GROQ_API_KEY")
if not api_key:
    raise RuntimeError("GROQ_API_KEY não está configurada.")
```

O painel segue esse princípio ao inicializar o agente: uma credencial ausente
é um erro explícito, não um valor padrão fictício.

## APIs principais e resultado

| API | Função |
|---|---|
| `load_dotenv(path, override=False)` | Lê pares do `.env` e preenche variáveis ausentes. |
| `find_dotenv()` | Procura um arquivo em diretórios ancestrais. |
| `dotenv_values(path)` | Retorna pares de configuração sem alterar `os.environ`. |
| `os.environ.get(name)` | Lê a configuração já efetiva no processo. |

O exemplo imprime somente `True` ou `False` para indicar se `GROQ_MODEL`
está definida; nunca revela a chave. `load_dotenv` com `override=False`
preserva o valor que veio do container/shell.

## Comparar carga no ambiente e leitura isolada

```python
from dotenv import dotenv_values, load_dotenv

valores = dotenv_values(".env.example")
carregado = load_dotenv(".env", override=False)
print(valores.get("APP_ENV"), carregado)
```

`dotenv_values` retorna valores sem alterar o processo; `load_dotenv` injeta
no ambiente apenas o que ainda não estiver definido. Se o exemplo tiver
`APP_ENV=development` e o `.env` existir, a saída terá `development True`.
Não imprima `valores` inteiro em arquivo de log: ele pode conter chaves.

## Arquivos, interpolação e prioridade de ambiente

`load_dotenv(dotenv_path, override=False)` lê um caminho definido; com
`override=False`, uma variável já definida pelo sistema operacional tem
prioridade. `dotenv_values` retorna um dicionário e não altera `os.environ`.
Linhas `.env` aceitam atribuições `CHAVE=valor`; valores entre aspas e
referências como `${OUTRA_VARIAVEL}` podem ser interpretados pelo parser.
Não use arquivo `.env` como armazenamento seguro para produção.

```python
from dotenv import dotenv_values

configuracao = dotenv_values(stream=None, verbose=False, interpolate=True)
print("GROQ_API_KEY" in configuracao)
```

Este exemplo tenta ler o `.env` padrão no diretório de trabalho e imprime
somente presença, nunca o segredo. Para não depender do diretório atual,
passe um caminho explícito: `dotenv_values(".env.example")`.

### Arquivo de exemplo seguro e obrigatoriedade

Mantenha `.env.example` com nomes e valores não secretos para orientar a
configuração; exclua `.env` real do controle de versão. Use `os.environ.get`
e valide variáveis obrigatórias na inicialização para que ausência de chave
apareça como erro, não como comportamento parcial.

```python
import os
from dotenv import load_dotenv

load_dotenv(".env", override=False)
modelo = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
chave = os.environ.get("GROQ_API_KEY")
if not chave:
    raise RuntimeError("Defina GROQ_API_KEY no ambiente.")
print(modelo, bool(chave))
```

Com a variável configurada, a saída é o identificador do modelo e `True`;
sem a chave, o programa encerra com erro explícito. Nunca imprima `chave`.
Em containers, prefira injetar variáveis pelo ambiente de execução, com acesso
restrito ao segredo.

## Referência ampliada das principais APIs: referência prática por biblioteca

## python-dotenv: visão de API

Lê configuração `.env` para o ambiente de processo.

`override=False` preserva valores já definidos no processo. `.env` não é cofre. Use caminhos explícitos e valide obrigatórios sem imprimir o segredo.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 `dashboard/app.py` carrega `.env` sem sobrescrever Docker/shell e lê `CALANGO_DB`.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `load_dotenv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `dotenv_values` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `find_dotenv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `get_key` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `set_key` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `unset_key` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `override` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `interpolate` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `DotEnv` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
from dotenv import dotenv_values
values=dotenv_values(".env.example")
print("GROQ_MODEL" in values)

```

Saída esperada:

```text
True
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

print(version("python-dotenv"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
