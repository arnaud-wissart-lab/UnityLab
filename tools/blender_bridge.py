"""Pont local minimal pour piloter Blender sans contrôle du Bureau.

Le pont surveille des commandes JSON déposées dans ``tools/bridge_commands``.
Chaque commande référence un script Python situé dans le projet. Aucun port
réseau n'est ouvert et aucun code n'est récupéré à distance.
"""

from __future__ import annotations

import json
import runpy
import traceback
from datetime import datetime, timezone
from pathlib import Path

import bpy


PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMMAND_ROOT = PROJECT_ROOT / "tools" / "bridge_commands"
LOG_ROOT = PROJECT_ROOT / "logs"
STATUS_PATH = LOG_ROOT / "blender_bridge_status.json"


def _write_json(path: Path, payload: dict) -> None:
    """Écrit un fichier JSON de manière atomique."""

    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(path)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _execute(command_path: Path) -> None:
    command = json.loads(command_path.read_text(encoding="utf-8"))
    command_id = str(command.get("id", command_path.stem))
    relative_script = Path(command["script"])
    script_path = (PROJECT_ROOT / relative_script).resolve()

    if PROJECT_ROOT not in script_path.parents:
        raise ValueError("Le script demandé doit rester dans le projet.")
    if not script_path.is_file():
        raise FileNotFoundError(script_path)

    started_at = _utc_now()
    _write_json(
        STATUS_PATH,
        {
            "state": "running",
            "command_id": command_id,
            "script": str(relative_script),
            "started_at": started_at,
        },
    )

    try:
        runpy.run_path(
            str(script_path),
            init_globals={
                "PROJECT_ROOT": PROJECT_ROOT,
                "BRIDGE_COMMAND": command,
            },
        )
    except Exception:
        error = traceback.format_exc()
        _write_json(
            STATUS_PATH,
            {
                "state": "failed",
                "command_id": command_id,
                "script": str(relative_script),
                "started_at": started_at,
                "finished_at": _utc_now(),
                "error": error,
            },
        )
        command_path.replace(command_path.with_suffix(".failed"))
        print(error)
        return

    _write_json(
        STATUS_PATH,
        {
            "state": "completed",
            "command_id": command_id,
            "script": str(relative_script),
            "started_at": started_at,
            "finished_at": _utc_now(),
        },
    )
    command_path.replace(command_path.with_suffix(".done"))


def poll_commands() -> float:
    """Exécute au plus une commande et reprogramme le prochain contrôle."""

    try:
        command_paths = sorted(COMMAND_ROOT.glob("*.json"))
        if command_paths:
            _execute(command_paths[0])
    except Exception:
        error = traceback.format_exc()
        _write_json(
            STATUS_PATH,
            {
                "state": "bridge_failed",
                "finished_at": _utc_now(),
                "error": error,
            },
        )
        print(error)
    return 0.75


COMMAND_ROOT.mkdir(parents=True, exist_ok=True)
LOG_ROOT.mkdir(parents=True, exist_ok=True)
_write_json(
    STATUS_PATH,
    {
        "state": "ready",
        "started_at": _utc_now(),
        "project_root": str(PROJECT_ROOT),
    },
)

if not bpy.app.timers.is_registered(poll_commands):
    bpy.app.timers.register(poll_commands, first_interval=0.5, persistent=True)

print(f"Pont Blender prêt : {COMMAND_ROOT}")
