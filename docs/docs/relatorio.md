# Relatório técnico

O relatório de implementação está no arquivo `Relatorio_Atividade03.md`, na
raiz do projeto. Para gerar sua versão PDF atualizada:

```powershell
python -m pip install -r pdf\requirements.txt
python pdf\generate_report_pdf.py Relatorio_Atividade03.md -o Relatorio_Atividade03_final.pdf
```

O guia também pode ser gerado em PDF:

```powershell
python pdf\generate_report_pdf.py docs\docs\guia_do_usuario.md -o Guia_do_Usuario_final.pdf
```

Os PDFs usam a capa acadêmica da Atividade 02, adaptada com a marca Calango Agro
e o brasão da PUC Minas. Eles registram arquitetura, regras, implementação e
validações; capturas de execução real do Prefect UI, saídas de terminal e
resultados dos testes são entregues separadamente como `evidencias.pdf`.
