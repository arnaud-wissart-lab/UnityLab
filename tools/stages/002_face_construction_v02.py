"""Crée le visage de construction v02 sur la topologie officielle de MPFB.

La scène conserve une copie MPFB verrouillée, une base anatomique cuite sans
géométrie auxiliaire et une copie de construction dotée d’une forme sculptée
non destructive et d’une subdivision. Aucun remesh voxel n’est utilisé.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


ROOT = Path(globals().get("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
V05_PATH = ROOT / "source" / "checkpoints" / "001_proportions_v05.blend"
V01_PATH = ROOT / "source" / "checkpoints" / "002_face_construction_v01.blend"
OUTPUT_PATH = ROOT / "source" / "checkpoints" / "002_face_construction_v02.blend"
PREVIEW_ROOT = ROOT / "previews"
METRICS_PATH = ROOT / "logs" / "002_face_construction_v02_metrics.json"

EXPECTED_V05_SHA256 = "F7FD42CF653A2C9FB33D813DD78C5D5BB6B9495EDFF8362A333A93E387D78CF7"
EXPECTED_V01_SHA256 = "FFD501A08DD59FA56A85CA98DAF5C4DD122EECA5660235E3A72B400F264E6BFB"

TARGET_WEIGHTS = {
    # Silhouette générale proche de la v05 verrouillée.
    "torso/torso-vshape-incr.target.gz": 0.38,
    "torso/measure-frontchest-dist-incr.target.gz": 0.18,
    "torso/measure-waist-circ-decr.target.gz": 0.12,
    "torso/measure-hips-circ-decr.target.gz": 0.06,
    "torso/torso-muscle-pectoral-incr.target.gz": 0.30,
    "torso/torso-muscle-dorsi-incr.target.gz": 0.24,
    "stomach/stomach-tone-incr.target.gz": 0.25,
    "pelvis/pelvis-tone-incr.target.gz": 0.18,
    "buttocks/buttocks-volume-decr.target.gz": 0.08,
    "neck/measure-neck-circ-decr.target.gz": 0.06,
    "arms/l-upperarm-muscle-incr.target.gz": 0.22,
    "arms/r-upperarm-muscle-incr.target.gz": 0.22,
    "arms/l-lowerarm-muscle-incr.target.gz": 0.16,
    "arms/r-lowerarm-muscle-incr.target.gz": 0.16,
    "legs/l-upperleg-muscle-incr.target.gz": 0.18,
    "legs/r-upperleg-muscle-incr.target.gz": 0.18,
    "legs/l-lowerleg-muscle-incr.target.gz": 0.14,
    "legs/r-lowerleg-muscle-incr.target.gz": 0.14,
    # Crâne et plans principaux.
    "head/head-square.target.gz": 0.50,
    "head/head-rectangular.target.gz": 0.28,
    "head/head-scale-horiz-incr.target.gz": 0.10,
    "head/head-back-scale-depth-incr.target.gz": 0.02,
    "head/head-scale-depth-decr.target.gz": 0.08,
    "head/head-fat-decr.target.gz": 0.42,
    "forehead/forehead-temple-decr.target.gz": 0.12,
    "forehead/forehead-trans-backward.target.gz": 0.08,
    "eyebrows/eyebrows-trans-forward.target.gz": 0.44,
    "eyebrows/eyebrows-trans-down.target.gz": 0.12,
    "eyebrows/eyebrows-angle-down.target.gz": 0.10,
    # Orbites, pommettes et joues sèches.
    "eyes/l-eye-scale-decr.target.gz": 0.14,
    "eyes/r-eye-scale-decr.target.gz": 0.14,
    "eyes/l-eye-push1-in.target.gz": 0.34,
    "eyes/r-eye-push1-in.target.gz": 0.34,
    "eyes/l-eye-push2-in.target.gz": 0.24,
    "eyes/r-eye-push2-in.target.gz": 0.24,
    "eyes/l-eye-eyefold-down.target.gz": 0.08,
    "eyes/r-eye-eyefold-down.target.gz": 0.08,
    "eyes/l-eye-height2-decr.target.gz": 0.10,
    "eyes/r-eye-height2-decr.target.gz": 0.10,
    "eyes/l-eye-height3-decr.target.gz": 0.08,
    "eyes/r-eye-height3-decr.target.gz": 0.08,
    "cheek/l-cheek-bones-incr.target.gz": 0.54,
    "cheek/r-cheek-bones-incr.target.gz": 0.54,
    "cheek/l-cheek-trans-up.target.gz": 0.16,
    "cheek/r-cheek-trans-up.target.gz": 0.16,
    "cheek/l-cheek-volume-decr.target.gz": 0.38,
    "cheek/r-cheek-volume-decr.target.gz": 0.38,
    "cheek/l-cheek-inner-decr.target.gz": 0.10,
    "cheek/r-cheek-inner-decr.target.gz": 0.10,
    # Mandibule et menton forts mais non cubiques.
    "chin/chin-bones-incr.target.gz": 0.34,
    "chin/chin-width-incr.target.gz": 0.46,
    "chin/chin-prominent-incr.target.gz": 0.28,
    "chin/chin-height-incr.target.gz": 0.20,
    "chin/chin-jaw-drop-incr.target.gz": 0.12,
    "chin/chin-prognathism-incr.target.gz": 0.10,
    "chin/chin-triangle.target.gz": 0.08,
    # Nez droit et structuré.
    "nose/nose-greek-incr.target.gz": 0.34,
    "nose/nose-curve-concave.target.gz": 0.06,
    "nose/nose-scale-vert-incr.target.gz": 0.18,
    "nose/nose-scale-depth-incr.target.gz": 0.16,
    "nose/nose-width1-decr.target.gz": 0.14,
    "nose/nose-width2-decr.target.gz": 0.08,
    "nose/nose-point-width-decr.target.gz": 0.05,
    "nose/nose-point-down.target.gz": 0.04,
    "nose/nose-flaring-decr.target.gz": 0.06,
    # Museau facial et bouche neutre.
    "mouth/mouth-scale-horiz-incr.target.gz": 0.12,
    "mouth/mouth-scale-depth-incr.target.gz": 0.05,
    "mouth/mouth-upperlip-volume-decr.target.gz": 0.34,
    "mouth/mouth-lowerlip-volume-incr.target.gz": 0.06,
    "mouth/mouth-cupidsbow-width-incr.target.gz": 0.08,
    "mouth/mouth-philtrum-volume-incr.target.gz": 0.08,
    # Oreilles plus proches du crâne.
    "ears/l-ear-scale-decr.target.gz": 0.08,
    "ears/r-ear-scale-decr.target.gz": 0.08,
    "ears/l-ear-wing-decr.target.gz": 0.22,
    "ears/r-ear-wing-decr.target.gz": 0.22,
    "ears/l-ear-flap-decr.target.gz": 0.10,
    "ears/r-ear-flap-decr.target.gz": 0.10,
    "ears/l-ear-rot-backward.target.gz": 0.08,
    "ears/r-ear-rot-backward.target.gz": 0.08,
}


def sha256(path: Path) -> str:
    """Calcule une empreinte SHA-256 en lecture seule."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def ensure_mpfb_loaded() -> None:
    """Active MPFB dans l’instance Blender visible si nécessaire."""

    if any(name.endswith("mpfb.services.humanservice") for name in sys.modules):
        return
    try:
        bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    except Exception as error:  # pragma: no cover - dépend de l’état de Blender
        raise RuntimeError("Impossible d’activer MPFB 2.0.16 dans Blender 5.1.2.") from error
    if not any(name.endswith("mpfb.services.humanservice") for name in sys.modules):
        raise RuntimeError("MPFB est activé mais son service humain reste introuvable.")


def dynamic_import(package_suffix: str, symbol: str):
    """Résout un symbole MPFB malgré le préfixe dynamique des extensions."""

    for module_name in tuple(sys.modules):
        if module_name.endswith(package_suffix):
            module = importlib.import_module(module_name)
            return getattr(module, symbol)
    raise RuntimeError(f"Module MPFB introuvable : *{package_suffix}")


def clear_scene() -> None:
    """Vide la scène courante sans enregistrer le checkpoint ouvert."""

    if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for collection in list(bpy.data.collections):
        if collection.users == 0:
            bpy.data.collections.remove(collection)
    for material in list(bpy.data.materials):
        bpy.data.materials.remove(material)
    for world in list(bpy.data.worlds):
        bpy.data.worlds.remove(world)


def create_collection(name: str, *, hidden: bool = False) -> bpy.types.Collection:
    """Crée une collection racine et règle sa visibilité."""

    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    collection.hide_viewport = hidden
    collection.hide_render = hidden
    return collection


def move_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    """Déplace un objet dans une collection unique."""

    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    collection.objects.link(obj)


def make_material(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float = 0.58,
) -> bpy.types.Material:
    """Crée un matériau de contrôle PBR simple."""

    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    principled = next(
        node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"
    )
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = 0.0
    return material


def make_wireframe_material() -> bpy.types.Material:
    """Crée un matériau révélant les arêtes du maillage de base."""

    material = bpy.data.materials.new("MAT_BaseTopology_Wireframe")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    diffuse = nodes.new("ShaderNodeBsdfPrincipled")
    diffuse.inputs["Base Color"].default_value = (0.42, 0.45, 0.48, 1.0)
    diffuse.inputs["Roughness"].default_value = 0.68
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0.01, 0.015, 0.02, 1.0)
    emission.inputs["Strength"].default_value = 0.8
    wire = nodes.new("ShaderNodeWireframe")
    wire.inputs["Size"].default_value = 0.00045
    mix = nodes.new("ShaderNodeMixShader")
    links.new(diffuse.outputs["BSDF"], mix.inputs[1])
    links.new(emission.outputs["Emission"], mix.inputs[2])
    links.new(wire.outputs["Fac"], mix.inputs[0])
    links.new(mix.outputs["Shader"], output.inputs["Surface"])
    return material


def make_silhouette_material() -> bpy.types.Material:
    """Crée un noir non éclairé pour un contrôle de silhouette strict."""

    material = bpy.data.materials.new("MAT_Silhouette_Black")
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return material


def assign_material(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    """Remplace les matériaux d’un objet par un seul matériau."""

    obj.data.materials.clear()
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.material_index = 0


def group_indices(obj: bpy.types.Object, group_name: str) -> list[int]:
    """Retourne les indices appartenant à un groupe MPFB."""

    group = obj.vertex_groups.get(group_name)
    if group is None:
        raise RuntimeError(f"Groupe MPFB absent : {group_name}")
    return [
        vertex.index
        for vertex in obj.data.vertices
        if any(element.group == group.index for element in vertex.groups)
    ]


def group_center(obj: bpy.types.Object, group_name: str) -> Vector:
    """Calcule le centre mondial d’un repère articulaire MPFB."""

    indices = group_indices(obj, group_name)
    mask_states = [
        (modifier, modifier.show_viewport)
        for modifier in obj.modifiers
        if modifier.type == "MASK"
    ]
    for modifier, _state in mask_states:
        modifier.show_viewport = False
    dependency_graph = bpy.context.evaluated_depsgraph_get()
    dependency_graph.update()
    evaluated = obj.evaluated_get(dependency_graph)
    try:
        center = sum(
            (evaluated.data.vertices[index].co for index in indices),
            Vector(),
        )
        return obj.matrix_world @ (center / len(indices))
    finally:
        for modifier, state in mask_states:
            modifier.show_viewport = state
        dependency_graph.update()


def evaluated_body_bounds(obj: bpy.types.Object) -> tuple[Vector, Vector]:
    """Calcule les limites après clés de forme et masque des auxiliaires."""

    dependency_graph = bpy.context.evaluated_depsgraph_get()
    dependency_graph.update()
    evaluated = obj.evaluated_get(dependency_graph)
    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=False,
        depsgraph=dependency_graph,
    )
    try:
        coordinates = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
        minimum = Vector(
            tuple(min(coordinate[axis] for coordinate in coordinates) for axis in range(3))
        )
        maximum = Vector(
            tuple(max(coordinate[axis] for coordinate in coordinates) for axis in range(3))
        )
        return minimum, maximum
    finally:
        bpy.data.meshes.remove(mesh)


def activate(obj: bpy.types.Object) -> None:
    """Active un objet de façon déterministe."""

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def apply_object_transform(obj: bpy.types.Object) -> None:
    """Applique position, rotation et échelle à un objet."""

    activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def load_target_stack(source: bpy.types.Object, TargetService, target_root: Path) -> None:
    """Charge les cibles morphologiques primaires et secondaires."""

    for relative_path, weight in TARGET_WEIGHTS.items():
        target_path = target_root / Path(relative_path)
        if not target_path.is_file():
            raise FileNotFoundError(target_path)
        TargetService.load_target(source, str(target_path), weight=weight)


def load_calibration_targets(source: bpy.types.Object, TargetService, target_root: Path) -> dict[str, object]:
    """Charge à zéro les cibles destinées aux longueurs verrouillées."""

    paths = {
        "shoulders": "torso/measure-shoulder-dist-incr.target.gz",
        "upper_arm": "arms/measure-upperarm-length-decr.target.gz",
        "lower_arm": "arms/measure-lowerarm-length-decr.target.gz",
        "left_fingers": "hands/l-hand-fingers-length-incr.target.gz",
        "right_fingers": "hands/r-hand-fingers-length-incr.target.gz",
    }
    keys = {}
    for name, relative_path in paths.items():
        keys[name] = TargetService.load_target(
            source,
            str(target_root / Path(relative_path)),
            weight=0.0,
        )
    return keys


def shoulder_distance(source: bpy.types.Object) -> float:
    """Mesure l’écart entre les centres articulaires des épaules."""

    left = group_center(source, "joint-l-shoulder")
    right = group_center(source, "joint-r-shoulder")
    return (left - right).length


def arm_chain_length(source: bpy.types.Object, side: str) -> float:
    """Mesure épaule–coude–poignet–extrémité du majeur."""

    names = [
        f"joint-{side}-shoulder",
        f"joint-{side}-elbow",
        f"joint-{side}-hand",
        f"joint-{side}-finger-3-4",
    ]
    points = [group_center(source, name) for name in names]
    return sum((points[index + 1] - points[index]).length for index in range(3))


def calibrate_linear(keys: list[object], measure, target: float, maximum: float = 1.5) -> float:
    """Résout un poids linéaire commun pour atteindre une mesure."""

    for key in keys:
        key.slider_max = max(1.0, maximum)
        key.value = 0.0
    bpy.context.view_layer.update()
    minimum = float(measure())
    for key in keys:
        key.value = 1.0
    bpy.context.view_layer.update()
    maximum_measure = float(measure())
    delta = maximum_measure - minimum
    if abs(delta) < 1e-8:
        raise RuntimeError("Une cible de calibration n’influence pas la mesure attendue.")
    weight = max(0.0, min(maximum, (target - minimum) / delta))
    for key in keys:
        key.value = weight
    bpy.context.view_layer.update()
    return weight


def create_clean_evaluated_copy(
    source: bpy.types.Object,
    name: str,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Cuit morphes et masque pour obtenir la topologie corporelle seule."""

    dependency_graph = bpy.context.evaluated_depsgraph_get()
    dependency_graph.update()
    evaluated = source.evaluated_get(dependency_graph)
    mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=True,
        depsgraph=dependency_graph,
    )
    mesh.name = f"{name}_Mesh"
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    working_mesh = bmesh.new()
    working_mesh.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(working_mesh, faces=working_mesh.faces)
    working_mesh.to_mesh(mesh)
    working_mesh.free()
    mesh.update()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    return obj


def gaussian_distance(coordinate: Vector, center: Vector, radii: Vector) -> float:
    """Retourne une influence ellipsoïdale lisse."""

    value = (
        ((coordinate.x - center.x) / radii.x) ** 2
        + ((coordinate.y - center.y) / radii.y) ** 2
        + ((coordinate.z - center.z) / radii.z) ** 2
    )
    return math.exp(-value)


def create_primary_sculpt(
    base: bpy.types.Object,
    collection: bpy.types.Collection,
    eye_left: Vector,
    eye_right: Vector,
    chin_z: float,
    head_top_z: float,
) -> bpy.types.Object:
    """Ajoute une sculpture primaire mesurée sans modifier la topologie."""

    sculpt = base.copy()
    sculpt.data = base.data.copy()
    sculpt.name = "Achilles_FaceConstruction_v02"
    sculpt.data.name = "Achilles_FaceConstruction_v02_Mesh"
    collection.objects.link(sculpt)
    basis = sculpt.shape_key_add(name="Basis", from_mix=False)
    primary = sculpt.shape_key_add(name="Achilles_PrimarySculpt_v02", from_mix=False)
    primary.value = 1.0

    eye_z = (eye_left.z + eye_right.z) * 0.5
    eye_y = (eye_left.y + eye_right.y) * 0.5
    face_height = head_top_z - chin_z

    for index, point in enumerate(primary.data):
        coordinate = basis.data[index].co.copy()
        if coordinate.z < chin_z - 0.02:
            continue

        # Arcades plus osseuses et yeux visuellement plus profondément implantés.
        brow = gaussian_distance(
            coordinate,
            Vector((0.0, eye_y - 0.003, eye_z + 0.024)),
            Vector((0.080, 0.048, 0.022)),
        )
        if coordinate.y < eye_y + 0.030:
            coordinate.y -= 0.0022 * brow

        # Pommettes hautes et latérales, symétriques.
        for sign in (-1.0, 1.0):
            cheek = gaussian_distance(
                coordinate,
                Vector((sign * 0.058, eye_y - 0.004, eye_z - 0.030)),
                Vector((0.032, 0.045, 0.030)),
            )
            coordinate.x += sign * 0.0023 * cheek
            coordinate.y -= 0.0012 * cheek

        # Angle mandibulaire un peu plus affirmé, avec menton encore resserré.
        jaw_z = chin_z + (0.24 * face_height)
        for sign in (-1.0, 1.0):
            jaw = gaussian_distance(
                coordinate,
                Vector((sign * 0.061, eye_y + 0.010, jaw_z)),
                Vector((0.036, 0.060, 0.035)),
            )
            coordinate.x += sign * 0.0038 * jaw

        chin = gaussian_distance(
            coordinate,
            Vector((0.0, eye_y - 0.008, chin_z + 0.020)),
            Vector((0.042, 0.055, 0.026)),
        )
        coordinate.y -= 0.0022 * chin
        coordinate.z -= 0.0005 * chin

        # Allonge légèrement le tiers inférieur pour retrouver une tête adulte
        # d’environ 23,8 cm sans toucher au sommet du crâne.
        lower_face = gaussian_distance(
            coordinate,
            Vector((0.0, eye_y + 0.004, chin_z + 0.045)),
            Vector((0.092, 0.085, 0.068)),
        )
        if coordinate.z < eye_z - 0.060 and coordinate.y < eye_y + 0.070:
            coordinate.z -= 0.0190 * lower_face

        # Occiput légèrement arrondi pour éviter une silhouette cubique.
        occiput = gaussian_distance(
            coordinate,
            Vector((0.0, eye_y + 0.135, eye_z + 0.050)),
            Vector((0.090, 0.070, 0.090)),
        )
        if coordinate.y > eye_y:
            coordinate.y += 0.0016 * occiput

        point.co = coordinate

    modifier = sculpt.modifiers.new("Subdivision_Construction", "SUBSURF")
    modifier.subdivision_type = "CATMULL_CLARK"
    modifier.levels = 1
    modifier.render_levels = 2
    modifier.show_in_editmode = True
    modifier.show_on_cage = False
    sculpt["sculpt_scope"] = "formes primaires et secondaires"
    sculpt["voxel_remesh_used"] = False
    return sculpt


def create_eye(
    name: str,
    center: Vector,
    collection: bpy.types.Collection,
    material: bpy.types.Material,
) -> bpy.types.Object:
    """Crée un globe oculaire séparé partiellement inséré dans l’orbite."""

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=48,
        ring_count=24,
        radius=0.01225,
        location=center,
    )
    eye = bpy.context.object
    eye.name = name
    move_to_collection(eye, collection)
    assign_material(eye, material)
    for polygon in eye.data.polygons:
        polygon.use_smooth = True
    apply_object_transform(eye)
    return eye


def count_topology(mesh: bpy.types.Mesh) -> dict[str, int]:
    """Compte faces, quadrilatères, triangles, n-gones et triangulation."""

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
    }


def count_subdivided_topology(obj: bpy.types.Object) -> dict[str, int]:
    """Évalue la topologie au niveau de subdivision de rendu."""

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
        return count_topology(mesh)
    finally:
        bpy.data.meshes.remove(mesh)
        modifier.levels = previous
        bpy.context.view_layer.update()


def pole_counts(mesh: bpy.types.Mesh) -> dict[str, int]:
    """Compte les valences principales du maillage de base."""

    valences = [0] * len(mesh.vertices)
    for edge in mesh.edges:
        for index in edge.vertices:
            valences[index] += 1
    return {
        "valence_3": sum(1 for value in valences if value == 3),
        "valence_5": sum(1 for value in valences if value == 5),
        "valence_6_or_more": sum(1 for value in valences if value >= 6),
    }


def look_at(camera: bpy.types.Object, target: Vector) -> None:
    """Oriente une caméra vers une cible avec Z comme axe vertical."""

    direction = target - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area_light(
    name: str,
    location: tuple[float, float, float],
    energy: float,
    size: float,
    collection: bpy.types.Collection,
    target: Vector,
) -> bpy.types.Object:
    """Ajoute une source surfacique orientée vers la tête."""

    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    light = bpy.data.objects.new(name, data)
    collection.objects.link(light)
    light.location = location
    look_at(light, target)
    return light


def setup_render_scene(
    center: Vector,
    collection: bpy.types.Collection,
) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    """Configure une projection orthographique et un éclairage latéral neutre."""

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.80
    scene.render.image_settings.color_depth = "8"

    world = bpy.data.worlds.new("World_Studio_Neutre")
    world.use_nodes = True
    background = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.018, 0.021, 0.026, 1.0)
    background.inputs["Strength"].default_value = 0.24
    scene.world = world

    camera_data = bpy.data.cameras.new("Camera_Face_Ortho")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 0.335
    camera_data.lens = 70.0
    camera = bpy.data.objects.new("Camera_Face_Ortho", camera_data)
    collection.objects.link(camera)
    scene.camera = camera

    lights = [
        add_area_light(
            "Key_Lateral",
            (-0.95, -1.25, center.z + 0.55),
            320.0,
            1.35,
            collection,
            center,
        ),
        add_area_light(
            "Fill_Soft",
            (1.15, -0.85, center.z + 0.12),
            100.0,
            1.80,
            collection,
            center,
        ),
        add_area_light(
            "Rim_Skull",
            (0.55, 0.90, center.z + 0.70),
            180.0,
            1.10,
            collection,
            center,
        ),
    ]
    return camera, lights


def render_view(
    camera: bpy.types.Object,
    target: Vector,
    location: Vector,
    path: Path,
) -> None:
    """Rend une vue orthographique avec cadrage constant."""

    camera.location = location
    look_at(camera, target)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def set_standard_render_state(
    sculpt: bpy.types.Object,
    eyes: list[bpy.types.Object],
    neutral: bpy.types.Material,
    eye_material: bpy.types.Material,
) -> None:
    """Rétablit l’état gris neutre avec subdivision et globes."""

    assign_material(sculpt, neutral)
    sculpt.modifiers["Subdivision_Construction"].show_render = True
    for eye in eyes:
        eye.hide_render = False
        assign_material(eye, eye_material)
    background = next(
        node
        for node in bpy.context.scene.world.node_tree.nodes
        if node.type == "BACKGROUND"
    )
    background.inputs["Color"].default_value = (0.018, 0.021, 0.026, 1.0)
    background.inputs["Strength"].default_value = 0.24


def render_checkpoint_views(
    sculpt: bpy.types.Object,
    eyes: list[bpy.types.Object],
    camera: bpy.types.Object,
    target: Vector,
    neutral: bpy.types.Material,
    eye_material: bpy.types.Material,
    black: bpy.types.Material,
    wireframe: bpy.types.Material,
) -> list[str]:
    """Produit toutes les vues publiques exigées pour la v02."""

    PREVIEW_ROOT.mkdir(parents=True, exist_ok=True)
    distance = 2.4
    positions = {
        "front": Vector((target.x, target.y - distance, target.z)),
        "left_profile": Vector((target.x + distance, target.y, target.z)),
        "right_profile": Vector((target.x - distance, target.y, target.z)),
        "left_three_quarter": Vector(
            (target.x + 1.70, target.y - 1.70, target.z)
        ),
        "right_three_quarter": Vector(
            (target.x - 1.70, target.y - 1.70, target.z)
        ),
        "top": Vector((target.x, target.y - 0.03, target.z + distance)),
        "jaw_inferior": Vector(
            (target.x, target.y - 1.55, target.z - 1.55)
        ),
    }
    rendered: list[str] = []
    set_standard_render_state(sculpt, eyes, neutral, eye_material)
    for suffix, location in positions.items():
        camera.data.ortho_scale = 0.255 if suffix == "top" else 0.335
        path = PREVIEW_ROOT / f"002_face_construction_v02_{suffix}.png"
        render_view(camera, target, location, path)
        rendered.append(str(path))
    camera.data.ortho_scale = 0.335

    # Contrôle explicite des cavités orbitales sans globes.
    for eye in eyes:
        eye.hide_render = True
    path = PREVIEW_ROOT / "002_face_construction_v02_orbits_without_eyes.png"
    render_view(camera, target, positions["front"], path)
    rendered.append(str(path))

    # Silhouette noire sans influence du matériau gris.
    assign_material(sculpt, black)
    sculpt.modifiers["Subdivision_Construction"].show_render = True
    background = next(
        node
        for node in bpy.context.scene.world.node_tree.nodes
        if node.type == "BACKGROUND"
    )
    background.inputs["Color"].default_value = (0.72, 0.72, 0.72, 1.0)
    background.inputs["Strength"].default_value = 0.8
    path = PREVIEW_ROOT / "002_face_construction_v02_silhouette_front.png"
    render_view(camera, target, positions["front"], path)
    rendered.append(str(path))

    # Wireframe du maillage de base sans subdivision.
    assign_material(sculpt, wireframe)
    sculpt.modifiers["Subdivision_Construction"].show_render = False
    background.inputs["Color"].default_value = (0.055, 0.065, 0.080, 1.0)
    background.inputs["Strength"].default_value = 0.35
    path = PREVIEW_ROOT / "002_face_construction_v02_wireframe.png"
    render_view(camera, target, positions["left_three_quarter"], path)
    rendered.append(str(path))

    set_standard_render_state(sculpt, eyes, neutral, eye_material)
    return rendered


def estimate_head_measurements(
    mesh: bpy.types.Mesh,
    eye_center: Vector,
    head_top: float,
) -> dict[str, float]:
    """Estime les mesures faciales sur la copie propre et cuite."""

    candidate_chin = [
        vertex.co.z
        for vertex in mesh.vertices
        if abs(vertex.co.x) < 0.070
        and vertex.co.y < eye_center.y + 0.035
        and vertex.co.z > eye_center.z - 0.140
        and vertex.co.z < eye_center.z - 0.045
    ]
    chin = min(candidate_chin) if candidate_chin else eye_center.z - 0.135
    head_vertices = [vertex.co for vertex in mesh.vertices if vertex.co.z >= chin]
    return {
        "head_top_z": head_top,
        "chin_bottom_z": chin,
        "head_height": head_top - chin,
        "cranial_width_including_ears": max(v.x for v in head_vertices)
        - min(v.x for v in head_vertices),
        "head_depth": max(v.y for v in head_vertices) - min(v.y for v in head_vertices),
        "head_center_y": (max(v.y for v in head_vertices) + min(v.y for v in head_vertices))
        * 0.5,
    }


def estimate_sculpted_chin(
    sculpt: bpy.types.Object,
    eye_center: Vector,
) -> float:
    """Estime le bas du menton sur la clé de sculpture active."""

    primary = sculpt.data.shape_keys.key_blocks["Achilles_PrimarySculpt_v02"]
    candidates = [
        point.co.z
        for point in primary.data
        if abs(point.co.x) < 0.070
        and point.co.y < eye_center.y + 0.035
        and point.co.z > eye_center.z - 0.155
        and point.co.z < eye_center.z - 0.045
    ]
    if not candidates:
        raise RuntimeError("Le menton sculpté n’a pas pu être mesuré.")
    return min(candidates)


def main() -> None:
    """Construit, rend, mesure et sauvegarde le checkpoint v02."""

    if tuple(bpy.app.version) != (5, 1, 2):
        raise RuntimeError(f"Blender 5.1.2 requis, version active : {bpy.app.version_string}")
    if sha256(V05_PATH) != EXPECTED_V05_SHA256:
        raise RuntimeError("L’empreinte de 001_proportions_v05.blend a changé.")
    if sha256(V01_PATH) != EXPECTED_V01_SHA256:
        raise RuntimeError("L’empreinte de 002_face_construction_v01.blend a changé.")

    ensure_mpfb_loaded()
    HumanService = dynamic_import("mpfb.services.humanservice", "HumanService")
    TargetService = dynamic_import("mpfb.services.targetservice", "TargetService")
    LocationService = dynamic_import("mpfb.services.locationservice", "LocationService")

    clear_scene()
    source_collection = create_collection("00_SOURCE_MPFB_LOCKED")
    base_collection = create_collection("01_BASE_TOPOLOGY_LOCKED", hidden=True)
    sculpt_collection = create_collection("02_FACE_CONSTRUCTION")
    eyes_collection = create_collection("03_EYE_GLOBES")
    utility_collection = create_collection("90_CAMERAS_AND_LIGHTS")

    neutral = make_material("MAT_Neutral_Gray", (0.47, 0.49, 0.52, 1.0), 0.62)
    eye_material = make_material("MAT_Eye_Construction", (0.62, 0.67, 0.70, 1.0), 0.42)
    black = make_silhouette_material()
    wireframe = make_wireframe_material()

    macro_details = TargetService.get_default_macro_info_dict()
    macro_details.update(
        {
            "gender": 0.0,
            "age": 0.43,
            "muscle": 0.68,
            "weight": 0.34,
            "proportions": 0.68,
            "height": 0.75,
        }
    )
    macro_details["race"] = {"asian": 0.0, "caucasian": 1.0, "african": 0.0}

    source = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=True,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro_details,
    )
    source.name = "MPFB_2.0.16_Source_CC0_Locked"
    move_to_collection(source, source_collection)
    target_root = Path(LocationService.get_mpfb_data("targets"))
    load_target_stack(source, TargetService, target_root)
    calibration_keys = load_calibration_targets(source, TargetService, target_root)

    # Normalisation à 1,800 m sur le corps visible.
    minimum, maximum = evaluated_body_bounds(source)
    height_scale = 1.800 / (maximum.z - minimum.z)
    source.scale = (height_scale, height_scale, height_scale)
    apply_object_transform(source)
    minimum, _ = evaluated_body_bounds(source)
    source.location.z -= minimum.z
    apply_object_transform(source)

    shoulder_weight = calibrate_linear(
        [calibration_keys["shoulders"]],
        lambda: shoulder_distance(source),
        0.470,
        maximum=4.0,
    )
    finger_weight = 0.10
    calibration_keys["left_fingers"].value = finger_weight
    calibration_keys["right_fingers"].value = finger_weight
    bpy.context.view_layer.update()
    arm_weight = calibrate_linear(
        [calibration_keys["upper_arm"], calibration_keys["lower_arm"]],
        lambda: (arm_chain_length(source, "l") + arm_chain_length(source, "r")) * 0.5,
        0.665,
    )

    left_eye_center = group_center(source, "joint-l-eye")
    right_eye_center = group_center(source, "joint-r-eye")
    _, body_maximum = evaluated_body_bounds(source)

    base = create_clean_evaluated_copy(
        source,
        "Achilles_BaseTopology_Locked",
        base_collection,
    )
    assign_material(base, neutral)
    source.hide_render = True
    measurements = estimate_head_measurements(
        base.data,
        (left_eye_center + right_eye_center) * 0.5,
        body_maximum.z,
    )
    sculpt = create_primary_sculpt(
        base,
        sculpt_collection,
        left_eye_center,
        right_eye_center,
        measurements["chin_bottom_z"],
        measurements["head_top_z"],
    )
    base_head_height = measurements["head_height"]
    measurements["base_head_height"] = base_head_height
    measurements["chin_bottom_z"] = estimate_sculpted_chin(
        sculpt,
        (left_eye_center + right_eye_center) * 0.5,
    )
    measurements["head_height"] = (
        measurements["head_top_z"] - measurements["chin_bottom_z"]
    )
    assign_material(sculpt, neutral)
    base.hide_viewport = True
    base.hide_render = True

    eyes = [
        create_eye("Eye_Globe_L", left_eye_center, eyes_collection, eye_material),
        create_eye("Eye_Globe_R", right_eye_center, eyes_collection, eye_material),
    ]

    head_center = Vector(
        (
            0.0,
            measurements["head_center_y"],
            (measurements["head_top_z"] + measurements["chin_bottom_z"]) * 0.5,
        )
    )
    camera, _lights = setup_render_scene(head_center, utility_collection)
    rendered_views = render_checkpoint_views(
        sculpt,
        eyes,
        camera,
        head_center,
        neutral,
        eye_material,
        black,
        wireframe,
    )

    base_topology = count_topology(base.data)
    subdivided_topology = count_subdivided_topology(sculpt)
    poles = pole_counts(base.data)
    final_minimum, final_maximum = evaluated_body_bounds(source)
    left_arm = arm_chain_length(source, "l")
    right_arm = arm_chain_length(source, "r")
    shoulders = shoulder_distance(source)
    anatomical_wingspan = shoulders + left_arm + right_arm

    scene = bpy.context.scene
    scene["checkpoint"] = "002_face_construction_v02"
    scene["source_proportions"] = "001_proportions_v05.blend"
    scene["experimental_previous_checkpoint"] = "002_face_construction_v01.blend"
    scene["mpfb_version"] = "2.0.16"
    scene["mpfb_build"] = "20260613"
    scene["mpfb_assets_license"] = "CC0-1.0"
    scene["mpfb_code_license"] = "GPL-3.0-or-later"
    scene["profile_reference_status"] = "profil strict 2003-2004 encore requis"
    scene["likeness_status"] = "non validée"
    scene["tertiary_details"] = False
    scene["voxel_remesh_used"] = False
    scene["body_height_m"] = final_maximum.z - final_minimum.z
    scene["anatomical_wingspan_m"] = anatomical_wingspan
    scene["head_height_estimate_m"] = measurements["head_height"]

    metrics = {
        "status": "construction_v02_created",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "blend_file": str(OUTPUT_PATH),
        "blender_version": bpy.app.version_string,
        "source_hashes": {
            "001_proportions_v05.blend": EXPECTED_V05_SHA256,
            "002_face_construction_v01.blend": EXPECTED_V01_SHA256,
        },
        "mpfb": {
            "version": "2.0.16",
            "build": "20260613",
            "official_source": "https://extensions.blender.org/add-ons/mpfb/",
            "code_license": "GPL-3.0-or-later",
            "bundled_assets_license": "CC0-1.0",
            "external_asset_packs": [],
        },
        "macro_details": macro_details,
        "target_weights": TARGET_WEIGHTS,
        "calibration_weights": {
            "shoulder_distance": shoulder_weight,
            "upper_and_lower_arm_length": arm_weight,
            "finger_length": finger_weight,
        },
        "measurements_m": {
            "body_height": final_maximum.z - final_minimum.z,
            "head_height_estimate": measurements["head_height"],
            "base_head_height_estimate": measurements["base_head_height"],
            "cranial_width_including_ears": measurements[
                "cranial_width_including_ears"
            ],
            "head_depth": measurements["head_depth"],
            "shoulder_joint_distance": shoulders,
            "left_shoulder_to_fingertip_chain": left_arm,
            "right_shoulder_to_fingertip_chain": right_arm,
            "anatomical_wingspan": anatomical_wingspan,
            "eye_center_distance": (left_eye_center - right_eye_center).length,
            "eye_globe_diameter": 0.0245,
        },
        "base_topology": base_topology,
        "subdivision_render_level": 2,
        "subdivided_topology": subdivided_topology,
        "poles": poles,
        "principal_pole_regions": [
            "contours orbitaires",
            "ailes du nez",
            "commissures des lèvres",
            "raccords zygomatiques",
            "implantation des oreilles",
        ],
        "sculpt_layers": ["Basis", "Achilles_PrimarySculpt_v02"],
        "rendered_views": rendered_views,
        "private_references_embedded": False,
        "likeness_validated": False,
        "tertiary_details_present": False,
    }
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    set_standard_render_state(sculpt, eyes, neutral, eye_material)
    source_collection.hide_viewport = True
    source_collection.hide_render = True
    activate(sculpt)
    scene.camera = camera
    scene.render.filepath = str(PREVIEW_ROOT / "002_face_construction_v02_front.png")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_PATH), check_existing=False)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


main()
