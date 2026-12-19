# pytest

## O que é e para que serve

pytest descobre e executa testes Python. O projeto o usa para dados, painel,
agente, API, fluxos e relatórios.

## Funcionalidades

Fixtures fornecem recursos controlados, `parametrize` cobre entradas diferentes
e `raises` verifica erros esperados. `monkeypatch` isola integrações externas.
`tmp_path` fornece um diretório temporário por teste; `caplog` captura logs
para inspeção. Fixtures podem receber dependências umas das outras e são
limpadas ao fim do escopo configurado.

## Exemplo didático

Salve em `test_exemplo.py` num diretório temporário:

```python
import pytest

@pytest.mark.parametrize(("valor", "esperado"), [(0, 0), (2, 20)])
def test_conversao(valor, esperado):
    assert valor * 10 == esperado
```

Execute `uv run pytest caminho\test_exemplo.py`; devem passar dois casos.

## No projeto

Trecho de `dashboard/test_servicos.py`:

```python
def test_comparacoes_e_historico_ausente():
    assert "insuficientes" in desvio(None, 1, "mm")
    assert "acima" in desvio(2, 1, "mm")
    assert "abaixo" in desvio(0, 1, "mm")
    with pytest.raises(ValueError):
        montar_contexto(
            Municipio(1, "Cidade", "MG", -19, -43),
            "Soja",
            {"daily_history": []},
            Path("base.sqlite"),
        )
```

Este é um teste real de `dashboard/test_servicos.py`. Ele verifica os desvios
abaixo/acima e a resposta a valor ausente; depois confirma que a falta de
histórico diário é tratada como erro. `pytest.raises` garante que o erro
esperado ocorra. Isso testa regras do código, não a precisão de uma previsão.
Execute a suíte do projeto com `uv run task test`.

Para executar apenas um teste parametrizado do projeto:

```powershell
uv run --no-sync pytest -q src\test_carteira_risco.py::test_temperatura_nos_limites
```

Na execução isolada de 15/12/2026, os quatro casos passaram; houve um aviso
do plugin de testes do Dash. O
[guia de testes](../testes.md#pytest-escrever-e-executar-testes)
explica o código real, `monkeypatch`, `tmp_path`, exceções e saídas.

Exemplo de teste que valida um erro esperado:

```python
def dividir(numerador: float, divisor: float) -> float:
    if divisor == 0:
        raise ValueError("O divisor não pode ser zero.")
    return numerador / divisor

def test_divisao_por_zero():
    with pytest.raises(ValueError, match="zero"):
        dividir(1, 0)
```

`raises` só aprova se a exceção compatível for lançada dentro do bloco; não
deve envolver mais código do que a operação que está sendo testada.

## Recursos principais e saída

| API | Para que serve |
|---|---|
| `test_*.py` / `test_*` | Convenção de descoberta de arquivos e funções de teste. |
| `@pytest.mark.parametrize` | Repete o teste com diferentes casos de entrada. |
| `@pytest.fixture` | Prepara dados/recursos reutilizáveis e define seu escopo de vida. |
| `pytest.raises(...)` | Confirma que um bloco lança a exceção esperada. |
| `monkeypatch` | Substitui atributos/variáveis durante um teste e reverte depois. |
| `tmp_path` | Fornece diretório temporário isolado para arquivos. |
| `caplog` | Captura logs emitidos durante o teste. |

O exemplo `test_conversao` roda duas vezes e, em sucesso, pytest mostra
`2 passed`. A função de divisão por zero roda uma vez e mostra `1 passed`;
se o erro não ocorrer ou a mensagem não corresponder, o teste falha com
localização e comparação do esperado.

## Fixtures, temporários e isolamento de dependências

`@pytest.fixture` prepara dados por teste e entrega seu retorno pelo nome do
argumento. `tmp_path` fornece diretório exclusivo; `monkeypatch` substitui
variáveis ou funções durante o teste e desfaz a mudança ao final; `capsys`
captura texto enviado a stdout/stderr. O objetivo é controlar o ambiente e
evitar dependência de rede, relógio real ou arquivos compartilhados.

```python
def ler_configuracao():
    import os
    return os.environ.get("APP_ENV", "local")

def test_configuracao_e_arquivo(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "teste")
    arquivo = tmp_path / "saida.txt"
    arquivo.write_text(ler_configuracao(), encoding="utf-8")
    assert arquivo.read_text(encoding="utf-8") == "teste"
```

O caso passa sem alterar o ambiente do processo depois do teste nem gravar
arquivo permanente. Fixtures também podem ser definidas em `conftest.py`;
use escopo `function` (padrão) para evitar compartilhar estado mutável.

### Selecionar e inspecionar testes

`pytest -q` reduz a verbosidade; `-k termo` seleciona por expressão; `-m nome`
seleciona testes marcados; `--collect-only` mostra descobertas sem executar.
Uma falha apresenta traceback, diff do `assert` e fixture/teste relacionados.
`pytest.raises` verifica exceção e `pytest.approx` compara números de ponto
flutuante dentro de tolerância.

```python
import pytest

@pytest.mark.parametrize("entrada,esperado", [(0, 0), (2, 20), (5, 50)])
def test_multiplica_por_dez(entrada, esperado):
    assert entrada * 10 == pytest.approx(esperado)
```

Execute `uv run pytest -q -k multiplica`; a saída de sucesso informa três
testes aprovados. Parametrize evita duplicar o corpo do teste, mas cada caso
deve representar uma fronteira ou comportamento relevante, não apenas aumentar
a contagem.

## Referência ampliada das principais APIs: referência prática por biblioteca

## pytest: visão de API

Descobre e executa testes Python.

Fixtures isolam setup/teardown. `raises` verifica exceção. `tmp_path` usa arquivo temporário. Parametrize cobre entradas sem duplicar o corpo.

## Conceitos e ciclo de uso

1. Identifique a classe ou função principal.
2. Configure parâmetros explícitos e estado mínimo.
3. Execute em dados locais ou transporte simulado.
4. Valide o objeto retornado e exceções específicas.
5. Integre o resultado com callback, fluxo, banco ou arquivo.
6. Confirme efeitos em sucesso e falha.

 A suíte cobre dataset, riscos, dashboard, agente, API, flows e PDF.

## Funções e classes principais

| Símbolo | Função |
|---|---|
| `fixture` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `parametrize` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `raises` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `approx` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `monkeypatch` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `tmp_path` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `caplog` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `capsys` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `mark` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `skip` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `xfail` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `collect-only` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `-k` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |
| `-q` | Símbolo da API pública; confirmar tipo, parâmetro e exceção na versão instalada. |

## Exemplo completo

```python
import pytest
@pytest.mark.parametrize("value",[1,2,3])
def test_positive(value): assert value>0

```

Saída esperada:

```text
3 passed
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

print(version("pytest"))
```

Compare o resultado com `pyproject.toml`, `uv.lock`, `docs/requirements.txt`
e o ambiente Docker. Releases diferentes podem alterar nomes, assinaturas,
comportamento de JSON, mensagens de exceção e requisitos de sistema.

## Documentação oficial

Use o nome da biblioteca, sua versão instalada e a API específica do exemplo:
consulte o manual oficial na documentação publicada pelo autor do pacote.
Nesta página, os exemplos foram escritos para o uso real do Calango Agro,
sem afirmar que a versão oficial ou uma assinatura externa foi copiada.
