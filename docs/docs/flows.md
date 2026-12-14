# Flows, regras e auditoria

## Coleta (`coletar-dados-climaticos`)

- Deployment `coleta-climatica-diaria`: `0 6 * * *`,
  `America/Sao_Paulo`.
- Lê e valida `carteira.csv`, reduzindo 40 apólices aos municípios únicos.
- Usa `.submit()` do Prefect para paralelizar uma task por município.
- Cada task consulta a API Open-Meteo e OpenWeatherMap, com duas novas
  tentativas automáticas.
- Temperaturas com diferença maior que 3 °C marcam município suspeito.
- Falhas são isoladas e registradas; taxa estritamente maior que 20% termina a
  coleta em `Failed`.

## Indenização (`processar-indenizacoes`)

Não possui agendamento. A Automation dispara o deployment apenas quando a
coleta entra em `Completed`. O flow lê o snapshot da data local e classifica
cada apólice:

1. Município falho/suspeito: conferência manual; nenhum pagamento ou alerta.
2. Chuva acumulada `< limite`: indenização `valor_segurado × fator`.
3. Caso contrário, `limite ≤ chuva ≤ 1,2 × limite` e previsão `< 5 mm` nos sete
   dias: alerta.
4. Demais apólices: sem ação.

## Persistência

```text
/opt/prefect/data/
├── coletas/AAAA-MM-DD/
│   ├── <run-id>.json
│   └── latest.json
└── indenizacoes/AAAA-MM-DD/
    ├── <run-id>.json
    └── latest.json
```

O volume Compose `climate_data` é montado por todas as réplicas do worker.
Snapshots por execução preservam histórico; `latest.json` permite que a
Automation localize a execução mais recente daquela data. Os dados diários
ficam em arquivos, não em Variables do Prefect.

Os campos dos snapshots incluem data, data/hora, apólices, valores recebidos
das fontes, falhas e decisões. Não incluem a chave do provedor.
