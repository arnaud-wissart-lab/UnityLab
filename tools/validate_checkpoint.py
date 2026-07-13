"""Valide un checkpoint Blender et écrit un rapport JSON.

Le fichier ``.blend`` doit être chargé avant ce script. Le chemin du rapport
est fourni après ``--`` avec l'option ``--output``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def parse_arguments() -> argparse.Namespace:
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    return parser.parse_args(arguments)


def object_world_bounds(obj: bpy.types.Object) -> list[Vector]:
    return [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]


def main() -> None:
    options = parse_arguments()
    output_path = Path(options.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    body_objects = [
        obj
        for obj in mesh_objects
        if not obj.name.startswith("Scale") and obj.name != "Ground_Checkpoint"
    ]

    bounds = [point for obj in body_objects for point in object_world_bounds(obj)]
    minimum = Vector((min(point.x for point in bounds), min(point.y for point in bounds), min(point.z for point in bounds)))
    maximum = Vector((max(point.x for point in bounds), max(point.y for point in bounds), max(point.z for point in bounds)))

    isolated_vertices = 0
    degenerate_faces = 0
    triangle_count = 0
    unapplied_transforms: list[str] = []

    for obj in mesh_objects:
        used_vertices = {vertex_index for edge in obj.data.edges for vertex_index in edge.vertices}
        isolated_vertices += len(obj.data.vertices) - len(used_vertices)
        degenerate_faces += sum(1 for polygon in obj.data.polygons if polygon.area <= 1e-12)
        triangle_count += sum(max(1, len(polygon.vertices) - 2) for polygon in obj.data.polygons)

        scale_applied = all(abs(component - 1.0) <= 1e-6 for component in obj.scale)
        rotation_applied = all(abs(component) <= 1e-6 for component in obj.rotation_euler)
        if not scale_applied or not rotation_applied:
            unapplied_transforms.append(obj.name)

    materials = sorted(
        {
            slot.material.name
            for obj in mesh_objects
            for slot in obj.material_slots
            if slot.material is not None
        }
    )

    report = {
        "blend_file": bpy.data.filepath,
        "checkpoint": bpy.context.scene.get("checkpoint", "inconnu"),
        "mesh_object_count": len(mesh_objects),
        "body_bounds_m": {
            "minimum": list(minimum),
            "maximum": list(maximum),
            "dimensions": list(maximum - minimum),
        },
        "triangle_count": triangle_count,
        "material_count": len(materials),
        "materials": materials,
        "isolated_vertices": isolated_vertices,
        "degenerate_faces": degenerate_faces,
        "unapplied_transforms": unapplied_transforms,
        "status": "ok" if isolated_vertices == 0 and degenerate_faces == 0 else "à_corriger",
        "scope": "Blocage des proportions, non destiné à l'export Unity.",
    }
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


main()
