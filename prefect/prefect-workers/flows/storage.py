"""Persistência de snapshots diários compartilhados por todos os workers."""

import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any


def data_root() -> Path:
    """Retorna a raiz persistente configurada para os resultados.

    Returns:
        Caminho absoluto definido por ``CLIMATE_DATA_DIR`` ou ``data``.
    """
    return Path(os.environ.get("CLIMATE_DATA_DIR", "data")).resolve()


def _write_json_atomically(path: Path, payload: dict[str, Any]) -> None:
    """Grava JSON em arquivo temporário e substitui o destino atomicamente.

    Args:
        path: Caminho de destino do arquivo.
        payload: Conteúdo serializável do snapshot.

    Raises:
        OSError: Se a criação, gravação, substituição ou remoção falhar.
        TypeError: Se o payload não puder ser serializado como JSON.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=".snapshot-",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(payload, temporary_file, ensure_ascii=False, indent=2)
            temporary_file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def save_snapshot(
    category: str,
    reference_date: str,
    payload: dict[str, Any],
) -> Path:
    """Guarda uma versão da execução e atualiza o ponteiro mais recente.

    Args:
        category: Categoria do snapshot, como ``coletas`` ou ``indenizacoes``.
        reference_date: Data usada para agrupar os snapshots.
        payload: Conteúdo da execução; ``run_id`` identifica a versão quando
            presente.

    Returns:
        Caminho do arquivo versionado criado.
    """
    run_id = str(payload.get("run_id") or uuid.uuid4())
    directory = data_root() / category / reference_date
    version_path = directory / f"{run_id}.json"
    latest_path = directory / "latest.json"
    _write_json_atomically(version_path, payload)
    _write_json_atomically(latest_path, payload)
    return version_path


def load_latest_snapshot(category: str, reference_date: str) -> dict[str, Any]:
    """Carrega o snapshot mais recente da categoria e data solicitadas.

    Args:
        category: Categoria do snapshot.
        reference_date: Data do snapshot no formato usado pela coleta.

    Returns:
        Conteúdo JSON do snapshot mais recente.

    Raises:
        FileNotFoundError: Se não houver snapshot para categoria e data.
        ValueError: Se o JSON não representar um objeto.
        json.JSONDecodeError: Se o arquivo contiver JSON inválido.
    """
    path = data_root() / category / reference_date / "latest.json"
    try:
        with path.open(encoding="utf-8") as source:
            payload = json.load(source)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"Não existe snapshot de {category} para {reference_date}."
        ) from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Snapshot inválido: {path}")
    return payload
