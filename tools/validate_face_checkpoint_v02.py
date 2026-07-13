"""Valide le checkpoint 002 v02 et sa fondation topologique MPFB."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


EXPECTED_V05_SHA256 = "F7FD42CF653A2C9FB33D813DD78C5D5BB6B9495EDFF8362A333A93E387D78CF7"
EXPECTED_V01_SHA256 = "FFD501A08DD59FA56A85CA98DAF5C4DD122EECA5660235E3A72B400F264E6BFB"
REQUIRED_OBJECTS = {
    "MPFB_2.0.16_Source_CC0_Locked",
    "Achilles_BaseTopology_Locked",
    "Achilles_FaceConstruction_v02",
    "Eye_Globe_L",
    "Eye_Globe_R",
    "Camera_Face_Ortho",
}
REQUIRED_COLLECTIONS = {
    "00_SOURCE_MPFB_LOCKED",
    "01_BASE_TOPOLOGY_LOCKED",
    "02_FACE_CONSTRUCTION",
    "03_EYE_GLOBES",
    "90_CAMERAS_AND_LIGHTS",
}


def parse_arguments() -> argparse.Namespace:
    """Lit le chemin du rapport après le séparateur Blender."""

    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    return parser.parse_args(arguments)


def sha256(path: Path) -> str:
    """Calcule l’empreinte SHA-256 d’un fichier."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def topology(mesh: bpy.types.Mesh) -> dict[str, int]:
    """Compte les éléments de topologie et les défauts simples."""

    used_vertices = {index for edge in mesh.edges for index in edge.vertices}
    working = bmesh.new()
    working.from_mesh(mesh)
    non_manifold_edges = sum(1 for edge in working.edges if not edge.is_manifold)
    boundary_edges = sum(1 for edge in working.edges if edge.is_boundary)
    working.free()
    return {
        "vertices": len(mesh.vertices),
        "edges": len(mesh.edges),
        "faces": len(mesh.polygons),
        "quads": sum(1 for face in mesh.polygons if len(face.vertices) == 4),
        "triangles": sum(1 for face in mesh.polygons if len(face.vertices) == 3),
        "ngons": sum(1 for face in mesh.polygons if len(face.vertices) > 4),
        "triangles_after_triangulation": sum(
            max(1, len(face.vertices) - 2) for face in mesh.polygons
        ),
        "isolated_vertices": len(mesh.vertices) - len(used_vertices),
        "degenerate_faces": sum(1 for face in mesh.polygons if face.area <= 1e-12),
        "non_manifold_edges": non_manifold_edges,
        "boundary_edges": boundary_edges,
    }


def pole_counts(mesh: bpy.types.Mesh) -> dict[str, int]:
    """Compte les valences inhabituelles utiles à l’audit de déformation."""

    valences = [0] * len(mesh.vertices)
    for edge in mesh.edges:
        for index in edge.vertices:
            valences[index] += 1
    return {
        "valence_3": sum(1 for valence in valences if valence == 3),
        "valence_5": sum(1 for valence in valences if valence == 5),
        "valence_6_or_more": sum(1 for valence in valences if valence >= 6),
    }


def symmetry_deviation(obj: bpy.types.Object) -> float:
    """Mesure l’écart maximal à la symétrie X du maillage sculpté."""

    shape = obj.data.shape_keys.key_blocks["Achilles_PrimarySculpt_v02"]
    coordinates = [obj.matrix_world @ point.co for point in shape.data]
    tree = KDTree(len(coordinates))
    for index, coordinate in enumerate(coordinates):
        tree.insert(coordinate, index)
    tree.balance()
    maximum = 0.0
    for coordinate in coordinates:
        mirrored = Vector((-coordinate.x, coordinate.y, coordinate.z))
        _point, _index, distance = tree.find(mirrored)
        maximum = max(maximum, distance)
    return maximum


def subdivided_topology(obj: bpy.types.Object) -> dict[str, int]:
    """Évalue le niveau de subdivision de rendu sans modifier le fichier."""

    modifier = obj.modifiers.get("Subdivision_Construction")
    previous = modifier.levels
    modifier.levels = modifier.render_levels
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    dependency_graph.update()
    evaluated = obj.evaluated_get(dependency_graph)
    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=False,
        depsgraph=dependency_graph,
    )
    try:
        return topology(mesh)
    finally:
        bpy.data.meshes.remove(mesh)
        modifier.levels = previous


def main() -> None:
    """Exécute les contrôles structurels, géométriques et de provenance."""

    options = parse_arguments()
    output = Path(options.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    root = output.parent.parent

    v05_path = root / "source" / "checkpoints" / "001_proportions_v05.blend"
    v01_path = root / "source" / "checkpoints" / "002_face_construction_v01.blend"
    current_path = Path(bpy.data.filepath)
    base = bpy.data.objects.get("Achilles_BaseTopology_Locked")
    sculpt = bpy.data.objects.get("Achilles_FaceConstruction_v02")
    if base is None or sculpt is None:
        raise RuntimeError("La base ou le maillage sculpté v02 est absent.")

    base_topology = topology(base.data)
    subdiv_topology = subdivided_topology(sculpt)
    poles = pole_counts(base.data)
    symmetry = symmetry_deviation(sculpt)
    object_names = {obj.name for obj in bpy.data.objects}
    collection_names = {collection.name for collection in bpy.data.collections}
    missing_objects = sorted(REQUIRED_OBJECTS - object_names)
    missing_collections = sorted(REQUIRED_COLLECTIONS - collection_names)
    transforms_not_applied = [
        obj.name
        for obj in (base, sculpt, bpy.data.objects["Eye_Globe_L"], bpy.data.objects["Eye_Globe_R"])
        if any(abs(value - 1.0) > 1e-6 for value in obj.scale)
        or any(abs(value) > 1e-6 for value in obj.rotation_euler)
        or any(abs(value) > 1e-6 for value in obj.location)
    ]
    unexpected_modifiers = [
        [obj.name, modifier.name, modifier.type]
        for obj in bpy.data.objects
        for modifier in obj.modifiers
        if obj.name == "Achilles_FaceConstruction_v02" and modifier.type != "SUBSURF"
    ]
    private_images = [
        image.filepath
        for image in bpy.data.images
        if "references_private" in image.filepath.lower()
    ]
    uv_layers = len(base.data.uv_layers)
    shape_keys = [key.name for key in sculpt.data.shape_keys.key_blocks]
    body_height = float(bpy.context.scene.get("body_height_m", 0.0))
    wingspan = float(bpy.context.scene.get("anatomical_wingspan_m", 0.0))
    head_height = float(bpy.context.scene.get("head_height_estimate_m", 0.0))

    failures: list[str] = []
    if sha256(v05_path) != EXPECTED_V05_SHA256:
        failures.append("v05 verrouillée modifiée")
    if sha256(v01_path) != EXPECTED_V01_SHA256:
        failures.append("v01 expérimentale modifiée")
    if missing_objects:
        failures.append("objets requis manquants")
    if missing_collections:
        failures.append("collections requises manquantes")
    if base_topology["triangles"] or base_topology["ngons"]:
        failures.append("base contenant des triangles ou n-gones")
    if base_topology["isolated_vertices"] or base_topology["degenerate_faces"]:
        failures.append("défaut géométrique sur la base")
    if transforms_not_applied:
        failures.append("transformations non appliquées")
    if unexpected_modifiers:
        failures.append("modificateur inattendu")
    if symmetry > 1e-4:
        failures.append("symétrie hors tolérance")
    if abs(body_height - 1.800) > 0.001:
        failures.append("hauteur hors tolérance")
    if abs(wingspan - 1.800) > 0.001:
        failures.append("envergure hors tolérance")
    if abs(head_height - 0.238) > 0.003:
        failures.append("hauteur de tête hors tolérance")
    if uv_layers == 0:
        failures.append("UV absentes")
    if shape_keys != ["Basis", "Achilles_PrimarySculpt_v02"]:
        failures.append("couches de sculpture inattendues")
    if private_images:
        failures.append("référence privée intégrée")
    if bpy.data.actions:
        failures.append("action parasite")

    payload = {
        "status": "ok" if not failures else "à_corriger",
        "blend_file": str(current_path),
        "blend_sha256": sha256(current_path),
        "blender_version": bpy.app.version_string,
        "checkpoint": bpy.context.scene.get("checkpoint"),
        "source_hashes_unchanged": {
            "001_proportions_v05.blend": sha256(v05_path),
            "002_face_construction_v01.blend": sha256(v01_path),
        },
        "missing_objects": missing_objects,
        "missing_collections": missing_collections,
        "base_topology": base_topology,
        "subdivided_topology_render_level_2": subdiv_topology,
        "poles": poles,
        "principal_pole_regions": [
            "contours orbitaires",
            "ailes du nez",
            "commissures des lèvres",
            "plans zygomatiques",
            "implantation des oreilles",
        ],
        "symmetry_max_deviation_m": symmetry,
        "measurements_m": {
            "body_height": body_height,
            "anatomical_wingspan": wingspan,
            "head_height_estimate": head_height,
        },
        "uv_layer_count": uv_layers,
        "shape_keys": shape_keys,
        "transforms_not_applied": transforms_not_applied,
        "unexpected_modifiers": unexpected_modifiers,
        "private_reference_images_embedded": private_images,
        "actions": [action.name for action in bpy.data.actions],
        "licenses": {
            "mpfb_code": bpy.context.scene.get("mpfb_code_license"),
            "mpfb_assets": bpy.context.scene.get("mpfb_assets_license"),
        },
        "blocking_failures": failures,
        "notes": [
            "Les arêtes de bord correspondent aux ouvertures anatomiques natives de la base MPFB.",
            "La subdivision reste non destructive et n’est pas destinée à l’export Unity à ce stade.",
            "La ressemblance n’est pas déclarée validée sans profil strict 2003-2004.",
        ],
    }
    output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if failures:
        raise RuntimeError("Validation v02 en échec : " + ", ".join(failures))


main()
