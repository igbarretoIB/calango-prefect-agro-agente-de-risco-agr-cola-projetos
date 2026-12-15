# pytest

## O que é e para que serve

pytest descobre e executa testes Python. O projeto o usa para dados, painel,
agente, API, fluxos e relatórios.

## Funcionalidades

Fixtures fornecem recursos controlados, `parametrize` cobre entradas diferentes
e `raises` verifica erros esperados. `monkeypatch` isola integrações externas.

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
assert "acima" in desvio(2, 1, "mm")
assert "abaixo" in desvio(0, 1, "mm")
```

Esses testes conferem a direção da comparação, não a precisão de uma previsão.
Execute a suíte do projeto com `uv run task test`.

Para executar apenas um teste parametrizado do projeto:

```powershell
uv run --no-sync pytest -q src\test_carteira_risco.py::test_temperatura_nos_limites
```

Na execução isolada de 15/12/2026, os quatro casos passaram; houve um aviso
do plugin de testes do Dash. O
[guia de testes](../testes.md#pytest-escrever-e-executar-testes)
explica o código real, `monkeypatch`, `tmp_path`, exceções e saídas.
