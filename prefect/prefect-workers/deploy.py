"""Registra os deployments diários de coleta e processamento de apólices."""

from datetime import timedelta
from pathlib import Path
from uuid import UUID

from prefect import flow
from prefect.automations import (
    Automation,
    EventTrigger,
    Posture,
    ResourceSpecification,
    RunDeployment,
)
from prefect.client.schemas.schedules import CronSchedule
from prefect.client.orchestration import get_client

AUTOMATION_NAME = "Processar indenizações após coleta concluída"


def register_indemnity_automation(
    collection_deployment_id: UUID,
    indemnity_deployment_id: UUID,
) -> None:
    """Cria ou atualiza a passagem de execução disparada somente no sucesso.

    Args:
        collection_deployment_id: UUID do deployment de coleta registrado.
        indemnity_deployment_id: UUID do deployment de processamento.

    Raises:
        RuntimeError: Se houver mais de uma Automation com o nome esperado.
        prefect.exceptions.PrefectException: Se a API Prefect rejeitar a
            leitura ou gravação da Automation.
    """
    automation = Automation(
        name=AUTOMATION_NAME,
        description=(
            "Inicia o processamento das apólices somente após a coleta "
            "climática ser concluída com sucesso."
        ),
        trigger=EventTrigger(
            expect={"prefect.flow-run.Completed"},
            match_related=ResourceSpecification(
                {
                    "prefect.resource.role": "flow",
                    "prefect.resource.name": "coletar-dados-climaticos",
                }
            ),
            posture=Posture.Reactive,
            threshold=1,
            within=timedelta(0),
        ),
        actions=[
            RunDeployment(
                source="selected",
                deployment_id=indemnity_deployment_id,
                parameters={
                    "referencia": {
                        "template": "{{ flow_run.start_time }}",
                        "__prefect_kind": "jinja",
                    }
                },
            )
        ],
    )

    with get_client(sync_client=True) as client:
        existing = client.read_automations_by_name(AUTOMATION_NAME)
        if len(existing) > 1:
            raise RuntimeError(
                f"Há mais de uma Automation chamada {AUTOMATION_NAME!r}; "
                "remova as duplicadas antes de registrar novamente."
            )
        if existing:
            automation.id = existing[0].id

    if automation.id is not None:
        automation.update()
    else:
        automation.create()

    print(f"Automation '{AUTOMATION_NAME}' registrada/atualizada.")


if __name__ == "__main__":
    collection_deployment_id = flow.from_source(
        source=str(Path(__file__).parent),
        entrypoint="flows/clima.py:coletar_dados_climaticos",
    ).deploy(
        name="coleta-climatica-diaria",
        work_pool_name="encontro-05",
        schedules=[
            CronSchedule(
                cron="0 6 * * *",
                timezone="America/Sao_Paulo",
            )
        ],
        tags=["calango-agro", "coleta"],
    )
    indemnity_deployment_id = flow.from_source(
        source=str(Path(__file__).parent),
        entrypoint="flows/clima.py:processar_indenizacoes",
    ).deploy(
        name="processar-indenizacoes",
        work_pool_name="encontro-05",
        tags=["calango-agro", "indenizacao"],
    )
    register_indemnity_automation(
        collection_deployment_id,
        indemnity_deployment_id,
    )
    print("Deployments registrados no work pool 'encontro-05'.")
    print("A Automation dispara indenizações somente após coleta concluída.")
