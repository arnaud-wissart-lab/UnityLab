"""Valide MPFB 2.0.16 dans Blender 5.1.2 sans toucher aux checkpoints.

Le script crée une base masculine à partir des seuls actifs intégrés à
l’extension, relève sa topologie, écrit un rapport JSON, puis termine. Il est
destiné à être exécuté dans une instance Blender isolée en mode arrière-plan.
"""

from __future__ import annotations

import importlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import bpy


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = PROJECT_ROOT / "logs" / "mpfb_2.0.16_blender_5.1.2_compatibility.json"


def dynamic_import(package_suffix: str, symbol: str):
    """Résout un symbole MPFB malgré le préfixe dynamique des extensions."""

    for module_name in tuple(sys.modules):
        if module_name.endswith(package_suffix):
            module = importlib.import_module(module_name)
            if not hasattr(module, symbol):
                raise AttributeError(
                    f"Le module {module_name} ne contient pas {symbol}."
                )
            return getattr(module, symbol)
    raise RuntimeError(f"Module MPFB introuvable : *{package_suffix}")


def count_polygons(mesh: bpy.types.Mesh) -> dict[str, int]:
    """Compte les faces selon leur nombre de côtés et leur triangulation."""

    quads = sum(1 for polygon in mesh.polygons if len(polygon.vertices) == 4)
    triangles = sum(1 for polygon in mesh.polygons if len(polygon.vertices) == 3)
    ngons = sum(1 for polygon in mesh.polygons if len(polygon.vertices) > 4)
    triangles_after_triangulation = sum(
        max(1, len(polygon.vertices) - 2) for polygon in mesh.polygons
    )
    return {
        "quads": quads,
        "triangles": triangles,
        "ngons": ngons,
        "triangles_after_triangulation": triangles_after_triangulation,
    }


def main() -> None:
    """Crée une base masculine neutre et consigne le résultat du contrôle."""

    if tuple(bpy.app.version) != (5, 1, 2):
        raise RuntimeError(
            f"Version Blender inattendue : {bpy.app.version_string}, 5.1.2 requise."
        )

    HumanService = dynamic_import("mpfb.services.humanservice", "HumanService")
    TargetService = dynamic_import("mpfb.services.targetservice", "TargetService")

    macro_details = TargetService.get_default_macro_info_dict()
    macro_details["gender"] = 0.0
    macro_details["race"] = {
        "asian": 0.0,
        "caucasian": 1.0,
        "african": 0.0,
    }

    human = HumanService.create_human(
        mask_helpers=False,
        detailed_helpers=False,
        extra_vertex_groups=False,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro_details,
    )
    human.name = "MPFB_Compatibility_Male_Base"
    mesh = human.data
    polygon_counts = count_polygons(mesh)

    if len(mesh.vertices) == 0 or polygon_counts["quads"] == 0:
        raise RuntimeError("MPFB a créé un maillage vide ou sans quadrilatères.")

    dimensions = [float(value) for value in human.dimensions]
    report = {
        "status": "compatible",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "blender_version": bpy.app.version_string,
        "mpfb_version": "2.0.16",
        "mpfb_build": "20260613",
        "installed_module": next(
            name for name in sys.modules if name.endswith("mpfb.services.humanservice")
        ),
        "created_object": human.name,
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "faces": len(mesh.polygons),
        **polygon_counts,
        "dimensions_m": {
            "x": dimensions[0],
            "y": dimensions[1],
            "z": dimensions[2],
        },
        "shape_keys": (
            len(mesh.shape_keys.key_blocks) if mesh.shape_keys is not None else 0
        ),
        "external_asset_packs_installed_for_test": [],
        "online_access_enabled": False,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("MPFB_TEST_OK")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
