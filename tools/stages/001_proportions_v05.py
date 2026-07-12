"""Crée ``001_proportions_v05.blend`` à partir de la v04 intacte.

Les ajustements réduisent les volumes extérieurs, affinent le profil et
conservent la hauteur, l'envergure ainsi que les longueurs squelettiques.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Callable

import bpy
from mathutils import Matrix, Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCE_PATH = ROOT / "source" / "checkpoints" / "001_proportions_v04.blend"
OUTPUT_PATH = ROOT / "source" / "checkpoints" / "001_proportions_v05.blend"
LOG_PATH = ROOT / "logs" / "001_proportions_v05_adjustments.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def world_bounds(obj: bpy.types.Object) -> tuple[Vector, Vector]:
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


def transform_vertices(
    obj: bpy.types.Object,
    transformation: Callable[[Vector], Vector],
) -> None:
    inverse_matrix = obj.matrix_world.inverted()
    for vertex in obj.data.vertices:
        world_position = obj.matrix_world @ vertex.co
        vertex.co = inverse_matrix @ transformation(world_position)
    obj.data.update()


def adjust_head() -> None:
    desired_head_height = 0.238
    current_head_height = 0.245
    factor = desired_head_height / current_head_height
    top = 1.800

    def compress_from_top(position: Vector) -> Vector:
        result = position.copy()
        result.z = top - ((top - result.z) * factor)
        return result

    for name in ("Cranium", "Jaw_Block"):
        transform_vertices(bpy.data.objects[name], compress_from_top)


def adjust_deltoids() -> None:
    desired_half_width = 0.065
    for name in ("Deltoid_L", "Deltoid_R"):
        obj = bpy.data.objects[name]
        minimum, maximum = world_bounds(obj)
        center = (minimum + maximum) * 0.5
        current_half_width = (maximum.x - minimum.x) * 0.5
        x_factor = desired_half_width / current_half_width

        def resize(position: Vector, *, pivot: Vector = center, factor: float = x_factor) -> Vector:
            result = position.copy()
            result.x = pivot.x + ((result.x - pivot.x) * factor)
            result.y = pivot.y + ((result.y - pivot.y) * 0.92)
            result.z = pivot.z + ((result.z - pivot.z) * 0.94)
            return result

        transform_vertices(obj, resize)


def adjust_torso() -> None:
    torso = bpy.data.objects["Torso_Blockout"]
    waist_factor = 0.315 / 0.290

    def reshape(position: Vector) -> Vector:
        result = position.copy()
        z = result.z

        waist_weight = math.exp(-((z - 1.10) / 0.115) ** 2)
        chest_weight = math.exp(-((z - 1.35) / 0.145) ** 2)
        abdomen_weight = math.exp(-((z - 1.07) / 0.105) ** 2)
        lumbar_weight = math.exp(-((z - 1.10) / 0.090) ** 2)
        upper_trapezius_weight = max(0.0, min(1.0, (z - 1.43) / 0.09))

        result.x *= 1.0 + ((waist_factor - 1.0) * waist_weight)
        result.x *= 1.0 - (0.035 * upper_trapezius_weight)

        if result.y < 0.0:
            result.y *= 1.0 + (0.11 * chest_weight) - (0.018 * abdomen_weight)
        else:
            result.y *= 1.0 + (0.025 * chest_weight)
            result.y -= 0.010 * lumbar_weight

            left_scapula = math.exp(-((result.x + 0.080) / 0.050) ** 2)
            right_scapula = math.exp(-((result.x - 0.080) / 0.050) ** 2)
            scapula_height = math.exp(-((z - 1.34) / 0.095) ** 2)
            result.y += 0.008 * max(left_scapula, right_scapula) * scapula_height

        thoracic_curve = -0.009 * chest_weight
        lumbar_curve = 0.004 * lumbar_weight
        lower_abdomen_curve = -0.004 * math.exp(-((z - 1.00) / 0.070) ** 2)
        result.y += thoracic_curve + lumbar_curve + lower_abdomen_curve
        return result

    transform_vertices(torso, reshape)


def adjust_neck() -> None:
    neck = bpy.data.objects["Neck"]
    minimum, maximum = world_bounds(neck)
    center = (minimum + maximum) * 0.5
    circumference_factor = 0.417 / 0.4495684794

    def resize(position: Vector) -> Vector:
        result = position.copy()
        result.x = center.x + ((result.x - center.x) * circumference_factor)
        result.y = center.y + ((result.y - center.y) * circumference_factor)
        return result

    transform_vertices(neck, resize)


def adjust_pelvis() -> None:
    pelvis = bpy.data.objects["Pelvis"]
    pivot = Vector((0.0, 0.012, 0.900))
    rotation = Matrix.Rotation(math.radians(4.0), 4, "X")

    def tilt_and_project(position: Vector) -> Vector:
        local = position - pivot
        result = pivot + (rotation @ local)
        if result.y > pivot.y:
            glute_height = math.exp(-((result.z - 0.90) / 0.105) ** 2)
            result.y += 0.020 * glute_height
        return result

    transform_vertices(pelvis, tilt_and_project)


def adjust_thighs() -> None:
    cross_section_factor = math.sqrt(0.95)
    for name in ("Thigh_L", "Thigh_R"):
        obj = bpy.data.objects[name]
        minimum, maximum = world_bounds(obj)
        center = (minimum + maximum) * 0.5

        def resize_and_connect(position: Vector, *, pivot: Vector = center) -> Vector:
            result = position.copy()
            result.x = pivot.x + ((result.x - pivot.x) * cross_section_factor)
            result.y = pivot.y + ((result.y - pivot.y) * cross_section_factor)
            if result.y > 0.0:
                upper_weight = max(0.0, min(1.0, (result.z - 0.70) / 0.18))
                result.y += 0.007 * upper_weight
            return result

        transform_vertices(obj, resize_and_connect)


def ensure_applied_transforms() -> None:
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in mesh_objects:
        obj.select_set(True)
    if mesh_objects:
        bpy.context.view_layer.objects.active = mesh_objects[0]
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")


if not SOURCE_PATH.is_file():
    raise FileNotFoundError(SOURCE_PATH)
if OUTPUT_PATH.exists():
    raise FileExistsError(f"La v05 existe déjà : {OUTPUT_PATH}")

source_hash_before = sha256(SOURCE_PATH)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE_PATH), load_ui=True, use_scripts=False)

adjust_head()
adjust_deltoids()
adjust_torso()
adjust_neck()
adjust_pelvis()
adjust_thighs()
ensure_applied_transforms()

scene = bpy.context.scene
scene["checkpoint"] = "001_proportions_v05"
scene["source_checkpoint"] = "001_proportions_v04"
scene["target_height_m"] = 1.800
scene["target_wingspan_m"] = 1.800
scene["artistic_status"] = "Silhouette à valider avant le visage de construction"

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_PATH), check_existing=False)

source_hash_after = sha256(SOURCE_PATH)
if source_hash_after != source_hash_before:
    raise RuntimeError("Le hash de la v04 a changé pendant la création de la v05.")

payload = {
    "source": str(SOURCE_PATH),
    "source_sha256_before": source_hash_before,
    "source_sha256_after": source_hash_after,
    "output": str(OUTPUT_PATH),
    "output_sha256": sha256(OUTPUT_PATH),
    "changes": {
        "desired_head_height_m": 0.238,
        "desired_deltoid_width_m": 0.600,
        "desired_waist_width_m": 0.315,
        "desired_neck_circumference_m": 0.417,
        "thigh_volume_factor": 0.95,
        "pelvis_tilt_degrees": 4.0,
    },
    "preserved": {
        "body_height_m": 1.800,
        "wingspan_m": 1.800,
        "crotch_landmark_m": 0.860,
        "arm_skeleton_lengths": True,
    },
}
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
LOG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Checkpoint v05 créé : {OUTPUT_PATH}")
print(f"v04 préservée : {source_hash_after}")
