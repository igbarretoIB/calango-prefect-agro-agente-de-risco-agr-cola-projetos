"""Respostas locais para consultas sobre seguro simulado."""

from agente.rastreamento import rastrear_operacao
from src.risco import avaliar_risco


def responder_seguro(
    cidade: str,
    cultura: str,
    clima: dict,
    apolice: dict,
    *,
    pergunta: str | None = None,
    historico: list[dict[str, str]] | None = None,
) -> str:
    """Calcula resposta local sobre risco e indenizacao simulada.

    Args:
        cidade: Nome e UF selecionados.
        cultura: Cultura selecionada.
        clima: Temperatura atual e chuva prevista para os proximos sete dias.
        apolice: Limites e valor segurado da simulacao.
        pergunta: Pergunta do usuario a incluir no trace, se ativado.
        historico: Mensagens anteriores a incluir no trace, se ativado.

    Returns:
        Texto com classificacao, limites e valores simulados por status.
    """
    entradas = {"pergunta": pergunta, "historico": historico or []}
    with rastrear_operacao("seguro", entradas=entradas) as trace:
        t = clima["temperature_current_c"]
        p = clima["rainfall_next_7d_mm"]
        minimo = apolice["precipitacao_minima_mm"]
        maximo = apolice["temperatura_maxima_c"]
        valor = apolice["valor_segurado"]
        status_t, status_p, status, fator = avaliar_risco(t, p, maximo, minimo)
        resposta = (
            f"**Simulação para {cidade} — {cultura}**\n\n"
            f"- Temperatura atual: {t:.1f} °C ({status_t}); limite máximo: {maximo:.1f} °C.\n"
            f"- Chuva prevista em sete dias: {p:.1f} mm ({status_p}); limite mínimo: {minimo:.1f} mm.\n"
            f"- Pior status: **{status}**; indenização simulada hoje: R$ {valor * fator:.2f}.\n\n"
            f"Temperatura: até 27 °C é Normal; acima de 27 °C até {maximo:.1f} °C é Alerta; acima disso é Crítico.\n\n"
            f"Chuva: abaixo de {minimo:.1f} mm é Crítico; de {minimo:.1f} a 15 mm é Alerta; acima de 15 mm é Normal.\n\n"
            f"Para o valor segurado simulado de R$ {valor:.2f}:\n\n"
            f"- Normal (0%): R$ 0,00.\n"
            f"- Alerta (10%): R$ {valor * 0.1:.2f}.\n"
            f"- Crítico (20%): R$ {valor * 0.2:.2f}.\n\n"
            "A chuva é previsão, não observação; valores e limites são simulados e "
            "não constituem cobertura contratada nem pagamento. Para outra cidade "
            "ou cultura, altere os filtros do painel."
        )
        if trace is not None:
            trace.outputs = {"resposta": resposta}
        return resposta
