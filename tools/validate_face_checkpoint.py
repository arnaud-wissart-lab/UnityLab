"""Valide le checkpoint de construction faciale chargé dans Blender."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


REQUIRED_OBJECTS = {
    "Head_Construction",
    "Eye_Globe_L",
    "Eye_Globe_R",
    "Ear_L",
    "Ear_R",
    "Neck",
}


def parse_arguments() -> argparse.Namespace:
    """Lit le chemin du rapport après le séparateur Blender."""

    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    return parser.parse_args(arguments)


def object_bounds(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    """Calcule les limites mondiales d'un objet."""

    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = Vector(
        (
            min(point.x for point in points),
            min(point.y for point in points),
            min(point.z for point in points),
        )
    )
    maximum = Vector(
        (
            max(point.x for point in points),
            max(point.y for point in points),
            max(point.z for point in points),
        )
    )
    return minimum, maximum


def symmetry_deviation(obj: bpy.types.Object) -> float:
    """Mesure l'écart maximal avec le miroir exact sur l'axe X."""

    coordinates = [obj.matrix_world @ vertex.co for vertex in obj.data.vertices]
    tree = KDTree(len(coordinates))
    for index, coordinate in enumerate(coordinates):
        tree.insert(coordinate, index)
    tree.balance()
    maximum_deviation = 0.0
    for coordinate in coordinates:
        mirrored = Vector((-coordinate.x, coordinate.y, coordinate.z))
        nearest, _, distance = tree.find(mirrored)
        if nearest is not None:
            maximum_deviation = max(maximum_deviation, distance)
    return maximum_deviation


def mesh_diagnostics(obj: bpy.types.Object) -> dict[str, int]:
    """Compte les anomalies géométriques simples d'un objet maillé."""

    used_vertices = {vertex_index for edge in obj.data.edges for vertex_index in edge.vertices}
    isolated_vertices = len(obj.data.vertices) - len(used_vertices)
    degenerate_faces = sum(1 for polygon in obj.data.polygons if polygon.area <= 1e-12)
    triangle_count = sum(max(1, len(polygon.vertices) - 2) for polygon in obj.data.polygons)

    working_mesh = bmesh.new()
    working_mesh.from_mesh(obj.data)
    non_manifold_edges = sum(1 for edge in working_mesh.edges if not edge.is_manifold)
    working_mesh.free()
    return {
        "isolated_vertices": isolated_vertices,
        "degenerate_faces": degenerate_faces,
        "triangle_count": triangle_count,
        "non_manifold_edges": non_manifold_edges,
    }


def main() -> None:
    """Exécute les contrôles géométriques et structurels."""

    options = parse_arguments()
    output_path = Path(options.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    mesh_objects = [obj for obj in scene.objects if obj.type == "MESH"]
    names = {obj.name for obj in scene.objects}
    missing_objects = sorted(REQUIRED_OBJECTS - names)
    head = bpy.data.objects.get("Head_Construction")
    if head is None:
        raise RuntimeError("Le maillage Head_Construction est absent.")

    diagnostics = {obj.name: mesh_diagnostics(obj) for obj in mesh_objects}
    total_isolated = sum(item["isolated_vertices"] for item in diagnostics.values())
    total_degenerate = sum(item["degenerate_faces"] for item in diagnostics.values())
    total_triangles = sum(item["triangle_count"] for item in diagnostics.values())

    minimum, maximum = object_bounds(head)
    head_dimensions = maximum - minimum
    symmetry = symmetry_deviation(head)
    unapplied_transforms = [
        obj.name
        for obj in mesh_objects
        if any(abs(component - 1.0) > 1e-6 for component in obj.scale)
        or any(abs(component) > 1e-6 for component in obj.rotation_euler)
    ]
    active_modifiers = {
        obj.name: [modifier.type for modifier in obj.modifiers]
        for obj in mesh_objects
        if obj.modifiers
    }
    materials = sorted(
        {
            slot.material.name
            for obj in mesh_objects
            for slot in obj.material_slots
            if slot.material is not None
        }
    )
    actions = sorted(action.name for action in bpy.data.actions)

    blocking_failures: list[str] = []
    if missing_objects:
        blocking_failures.append("objets requis manquants")
    if total_isolated:
        blocking_failures.append("sommets isolés")
    if total_degenerate:
        blocking_failures.append("faces dégénérées")
    if abs(head_dimensions.z - 0.238) > 0.001:
        blocking_failures.append("hauteur de tête hors tolérance")
    if symmetry > 0.001:
        blocking_failures.append("symétrie hors tolérance")
    if unapplied_transforms:
        blocking_failures.append("transformations non appliquées")

    payload = {
        "blend_file": bpy.data.filepath,
        "checkpoint": scene.get("checkpoint", "inconnu"),
        "source_checkpoint": scene.get("source_checkpoint", "inconnu"),
        "required_objects_missing": missing_objects,
        "head_bounds_m": {
            "minimum": list(minimum),
            "maximum": list(maximum),
            "dimensions": list(head_dimensions),
        },
        "head_symmetry_max_deviation_m": symmetry,
        "mesh_object_count": len(mesh_objects),
        "triangle_count_scene_construction": total_triangles,
        "isolated_vertices": total_isolated,
        "degenerate_faces": total_degenerate,
        "head_non_manifold_edges": diagnostics[head.name]["non_manifold_edges"],
        "unapplied_transforms": unapplied_transforms,
        "active_modifiers": active_modifiers,
        "materials": materials,
        "actions": actions,
        "blocking_failures": blocking_failures,
        "status": "ok" if not blocking_failures else "à_corriger",
        "scope": "Construction faciale, non destinée à l'export Unity.",
        "notes": [
            "Les guides de paupières sont des surfaces ouvertes masquées au rendu.",
            "Les oreilles conservent un modificateur de subdivision de construction.",
            "La retopologie faciale d'animation n'a pas commencé.",
        ],
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


main()
