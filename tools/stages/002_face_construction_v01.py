"""Crée le premier visage de construction à partir de la v05 verrouillée.

Le checkpoint reste limité aux formes primaires et secondaires. La tête est
un volume continu et symétrique ; les yeux et les oreilles restent des objets
séparés. Des groupes de sommets et des guides matérialisent les futures
boucles d'animation autour des yeux et de la bouche.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Iterable

import bmesh
import bpy
from mathutils import Vector


ROOT = Path(globals().get("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
BRIDGE_COMMAND = globals().get("BRIDGE_COMMAND", {})
SOURCE_PATH = ROOT / "source" / "checkpoints" / "001_proportions_v05.blend"
OUTPUT_PATH = ROOT / "source" / "checkpoints" / "002_face_construction_v01.blend"
PREVIEW_ROOT = ROOT / "previews"
LOG_PATH = ROOT / "logs" / "002_face_construction_v01_metrics.json"

HEAD_TOP_Z = 1.800
CHIN_BOTTOM_Z = 1.562
HEAD_CENTER_Z = (HEAD_TOP_Z + CHIN_BOTTOM_Z) * 0.5
EYE_CENTER_Z = 1.676
EYE_CENTER_X = 0.033


def sha256(path: Path) -> str:
    """Calcule l'empreinte d'un fichier sans le charger intégralement."""

    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def interpolate_profile(z: float, samples: tuple[tuple[float, float], ...]) -> float:
    """Interpole linéairement une valeur le long de l'axe vertical."""

    ordered = sorted(samples)
    if z <= ordered[0][0]:
        return ordered[0][1]
    if z >= ordered[-1][0]:
        return ordered[-1][1]
    for index in range(len(ordered) - 1):
        z0, value0 = ordered[index]
        z1, value1 = ordered[index + 1]
        if z0 <= z <= z1:
            factor = (z - z0) / (z1 - z0)
            smooth_factor = factor * factor * (3.0 - (2.0 * factor))
            return value0 + ((value1 - value0) * smooth_factor)
    return ordered[-1][1]


def gaussian(value: float, center: float, radius: float) -> float:
    """Retourne une influence gaussienne normalisée."""

    return math.exp(-((value - center) / radius) ** 2)


def signed_power(value: float, exponent: float) -> float:
    """Conserve le signe lors d'une puissance fractionnaire."""

    return math.copysign(abs(value) ** exponent, value)


def make_material(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float,
) -> bpy.types.Material:
    """Crée ou réinitialise un matériau de contrôle neutre."""

    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    principled = next(
        (node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"),
        None,
    )
    if principled is None:
        raise RuntimeError(f"Le matériau {name} ne contient aucun nœud Principled.")
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = 0.0
    return material


def replace_material(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    """Assigne un matériau unique à un objet."""

    obj.data.materials.clear()
    obj.data.materials.append(material)


def smooth_object(obj: bpy.types.Object) -> None:
    """Active l'ombrage lisse sur toutes les faces d'un maillage."""

    for polygon in obj.data.polygons:
        polygon.use_smooth = True


def remove_object(name: str) -> None:
    """Supprime un objet et son maillage devenus inutiles."""

    obj = bpy.data.objects.get(name)
    if obj is None:
        return
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if data is not None and data.users == 0:
        bpy.data.meshes.remove(data)


def create_collection(name: str) -> bpy.types.Collection:
    """Crée une collection dédiée au checkpoint."""

    previous = bpy.data.collections.get(name)
    if previous is not None:
        for obj in list(previous.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(previous)
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def link_object_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    """Déplace un objet dans une collection précise."""

    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    collection.objects.link(obj)


def append_superellipsoid(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    vertical_exponent: float = 1.0,
    horizontal_exponent: float = 1.0,
    segments: int = 40,
    rings: int = 20,
) -> None:
    """Ajoute un volume fermé à une liste de géométrie fusionnable."""

    start_index = len(vertices)
    center_vector = Vector(center)
    radius_x, radius_y, radius_z = radii
    vertices.append(tuple(center_vector + Vector((0.0, 0.0, radius_z))))

    for ring_index in range(1, rings):
        latitude = (math.pi * 0.5) - ((math.pi * ring_index) / rings)
        cosine_latitude = math.cos(latitude)
        sine_latitude = math.sin(latitude)
        latitude_radius = signed_power(cosine_latitude, vertical_exponent)
        z = radius_z * signed_power(sine_latitude, vertical_exponent)
        for segment_index in range(segments):
            longitude = (2.0 * math.pi * segment_index) / segments
            x = radius_x * latitude_radius * signed_power(math.cos(longitude), horizontal_exponent)
            y = radius_y * latitude_radius * signed_power(math.sin(longitude), horizontal_exponent)
            vertices.append(tuple(center_vector + Vector((x, y, z))))

    bottom_index = len(vertices)
    vertices.append(tuple(center_vector + Vector((0.0, 0.0, -radius_z))))

    first_ring = start_index + 1
    for segment_index in range(segments):
        next_segment = (segment_index + 1) % segments
        faces.append((start_index, first_ring + segment_index, first_ring + next_segment))

    for ring_index in range(rings - 2):
        ring_start = first_ring + (ring_index * segments)
        next_ring_start = ring_start + segments
        for segment_index in range(segments):
            next_segment = (segment_index + 1) % segments
            faces.append(
                (
                    ring_start + segment_index,
                    next_ring_start + segment_index,
                    next_ring_start + next_segment,
                    ring_start + next_segment,
                )
            )

    last_ring_start = first_ring + ((rings - 2) * segments)
    for segment_index in range(segments):
        next_segment = (segment_index + 1) % segments
        faces.append((last_ring_start + segment_index, bottom_index, last_ring_start + next_segment))


def apply_modifier_as_mesh(obj: bpy.types.Object, modifier: bpy.types.Modifier) -> None:
    """Évalue un modificateur par l'API de données, sans opérateur d'interface."""

    dependency_graph = bpy.context.evaluated_depsgraph_get()
    dependency_graph.update()
    evaluated = obj.evaluated_get(dependency_graph)
    evaluated_mesh = bpy.data.meshes.new_from_object(
        evaluated,
        preserve_all_data_layers=False,
        depsgraph=dependency_graph,
    )
    previous_mesh = obj.data
    obj.modifiers.clear()
    obj.data = evaluated_mesh
    evaluated_mesh.name = "Head_Construction_Mesh"
    if previous_mesh.users == 0:
        bpy.data.meshes.remove(previous_mesh)


def create_cutter(
    name: str,
    center: tuple[float, float, float],
    radii: tuple[float, float, float],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Crée un volume temporaire destiné à creuser une orbite."""

    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    append_superellipsoid(vertices, faces, center, radii, segments=48, rings=24)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def normalize_head_dimensions(obj: bpy.types.Object) -> None:
    """Rétablit la hauteur verrouillée et une largeur crânienne cohérente."""

    minimum, maximum = world_bounds([obj])
    current_height = maximum.z - minimum.z
    current_width = maximum.x - minimum.x
    height_factor = (HEAD_TOP_Z - CHIN_BOTTOM_Z) / current_height
    width_factor = 0.164 / current_width
    for vertex in obj.data.vertices:
        vertex.co.x *= width_factor
        vertex.co.z = CHIN_BOTTOM_Z + ((vertex.co.z - minimum.z) * height_factor)
    obj.data.update()


def append_anthropomorphic_base(
    vertices: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
) -> None:
    """Ajoute une enveloppe adulte profilée du crâne jusqu'au menton."""

    half_width_profile = (
        (1.562, 0.024),
        (1.575, 0.050),
        (1.590, 0.064),
        (1.610, 0.070),
        (1.630, 0.074),
        (1.650, 0.079),
        (1.675, 0.075),
        (1.700, 0.074),
        (1.720, 0.079),
        (1.740, 0.082),
        (1.760, 0.078),
        (1.780, 0.064),
        (1.793, 0.034),
        (1.800, 0.004),
    )
    front_depth_profile = (
        (1.562, 0.038),
        (1.575, 0.067),
        (1.590, 0.077),
        (1.610, 0.080),
        (1.630, 0.076),
        (1.650, 0.072),
        (1.675, 0.067),
        (1.700, 0.074),
        (1.720, 0.078),
        (1.745, 0.076),
        (1.770, 0.066),
        (1.790, 0.036),
        (1.800, 0.003),
    )
    back_depth_profile = (
        (1.562, 0.010),
        (1.580, 0.034),
        (1.610, 0.060),
        (1.650, 0.083),
        (1.690, 0.096),
        (1.730, 0.099),
        (1.760, 0.088),
        (1.785, 0.052),
        (1.800, 0.004),
    )
    squareness_profile = (
        (1.562, 2.0),
        (1.585, 2.8),
        (1.610, 3.2),
        (1.645, 2.7),
        (1.680, 2.3),
        (1.720, 2.2),
        (1.800, 2.0),
    )

    segment_count = 96
    ring_count = 64
    start_index = len(vertices)
    vertices.append((0.0, 0.0, HEAD_TOP_Z))
    for ring_index in range(1, ring_count):
        angle_vertical = (math.pi * ring_index) / ring_count
        z = HEAD_CENTER_Z + (((HEAD_TOP_Z - CHIN_BOTTOM_Z) * 0.5) * math.cos(angle_vertical))
        half_width = interpolate_profile(z, half_width_profile)
        front_depth = interpolate_profile(z, front_depth_profile)
        back_depth = interpolate_profile(z, back_depth_profile)
        squareness = interpolate_profile(z, squareness_profile)
        exponent = 2.0 / squareness
        for segment_index in range(segment_count):
            angle = (2.0 * math.pi * segment_index) / segment_count
            cosine = math.cos(angle)
            sine = math.sin(angle)
            x = half_width * signed_power(cosine, exponent)
            depth = front_depth if sine < 0.0 else back_depth
            y = depth * signed_power(sine, exponent)
            vertices.append((x, y, z))

    bottom_index = len(vertices)
    vertices.append((0.0, -0.030, CHIN_BOTTOM_Z))
    first_ring = start_index + 1
    for segment_index in range(segment_count):
        next_segment = (segment_index + 1) % segment_count
        faces.append((start_index, first_ring + segment_index, first_ring + next_segment))
    for ring_index in range(ring_count - 2):
        ring_start = first_ring + (ring_index * segment_count)
        next_ring_start = ring_start + segment_count
        for segment_index in range(segment_count):
            next_segment = (segment_index + 1) % segment_count
            faces.append(
                (
                    ring_start + segment_index,
                    next_ring_start + segment_index,
                    next_ring_start + next_segment,
                    ring_start + next_segment,
                )
            )
    last_ring_start = first_ring + ((ring_count - 2) * segment_count)
    for segment_index in range(segment_count):
        next_segment = (segment_index + 1) % segment_count
        faces.append((last_ring_start + segment_index, bottom_index, last_ring_start + next_segment))


def deform_continuous_features(obj: bpy.types.Object) -> None:
    """Inscrit les reliefs secondaires par déplacement doux de la surface."""

    for vertex in obj.data.vertices:
        coordinate = vertex.co
        if coordinate.y >= -0.020:
            continue
        front_weight = min(1.0, max(0.0, (-coordinate.y - 0.020) / 0.060))
        left_cheek = gaussian(coordinate.x, -0.050, 0.028)
        right_cheek = gaussian(coordinate.x, 0.050, 0.028)
        cheek_height = gaussian(coordinate.z, 1.648, 0.025)
        coordinate.y -= 0.0040 * max(left_cheek, right_cheek) * cheek_height * front_weight

        left_brow = gaussian(coordinate.x, -0.032, 0.026)
        right_brow = gaussian(coordinate.x, 0.032, 0.026)
        brow_height = gaussian(coordinate.z, 1.702, 0.012)
        coordinate.y -= 0.0035 * max(left_brow, right_brow) * brow_height * front_weight

        upper_lip = gaussian(coordinate.x, 0.0, 0.034) * gaussian(coordinate.z, 1.618, 0.0065)
        lower_lip = gaussian(coordinate.x, 0.0, 0.036) * gaussian(coordinate.z, 1.607, 0.0070)
        coordinate.y -= (0.0038 * upper_lip + 0.0045 * lower_lip) * front_weight

        chin = gaussian(coordinate.x, 0.0, 0.040) * gaussian(coordinate.z, 1.582, 0.018)
        coordinate.y -= 0.0055 * chin * front_weight
    obj.data.update()


def symmetrize_head(obj: bpy.types.Object) -> None:
    """Recopie exactement une moitié du maillage sur l'autre."""

    working_mesh = bmesh.new()
    working_mesh.from_mesh(obj.data)
    geometry = [*working_mesh.verts, *working_mesh.edges, *working_mesh.faces]
    bmesh.ops.symmetrize(
        working_mesh,
        input=geometry,
        direction="-X",
        dist=0.0002,
        use_shapekey=False,
    )
    working_mesh.to_mesh(obj.data)
    working_mesh.free()
    obj.data.update()


def create_head(material: bpy.types.Material, collection: bpy.types.Collection) -> bpy.types.Object:
    """Fusionne les principales masses anatomiques en une tête continue."""

    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    append_anthropomorphic_base(vertices, faces)
    components = (
        ((0.0, -0.076, 1.672), (0.014, 0.017, 0.043), 0.92, 0.90),
        ((0.0, -0.090, 1.642), (0.014, 0.014, 0.012), 0.90, 0.90),
        ((-0.012, -0.085, 1.635), (0.011, 0.010, 0.007), 0.90, 0.86),
        ((0.012, -0.085, 1.635), (0.011, 0.010, 0.007), 0.90, 0.86),
        ((0.0, -0.072, 1.614), (0.038, 0.013, 0.018), 0.82, 0.76),
    )
    for center, radii, vertical_exponent, horizontal_exponent in components:
        append_superellipsoid(
            vertices,
            faces,
            center,
            radii,
            vertical_exponent,
            horizontal_exponent,
        )

    mesh = bpy.data.meshes.new("Head_Construction_Components_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new("Head_Construction", mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)

    remesh = obj.modifiers.new(name="Fusion_Voxel_Construction", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.0018
    remesh.adaptivity = 0.0
    remesh.use_remove_disconnected = False
    remesh.use_smooth_shade = True
    apply_modifier_as_mesh(obj, remesh)

    smooth = obj.modifiers.new(name="Lissage_Construction", type="SMOOTH")
    smooth.factor = 0.42
    smooth.iterations = 7
    apply_modifier_as_mesh(obj, smooth)

    for side_name, center_x in (("L", -EYE_CENTER_X), ("R", EYE_CENTER_X)):
        cutter = create_cutter(
            f"Cutter_Orbit_{side_name}",
            (center_x, -0.069, EYE_CENTER_Z),
            (0.0130, 0.016, 0.0050),
            collection,
        )
        boolean = obj.modifiers.new(name=f"Orbite_{side_name}", type="BOOLEAN")
        boolean.operation = "DIFFERENCE"
        boolean.solver = "EXACT"
        boolean.object = cutter
        apply_modifier_as_mesh(obj, boolean)
        bpy.data.objects.remove(cutter, do_unlink=True)

    cleanup = obj.modifiers.new(name="Nettoyage_Voxel_Construction", type="REMESH")
    cleanup.mode = "VOXEL"
    cleanup.voxel_size = 0.0015
    cleanup.adaptivity = 0.0
    cleanup.use_remove_disconnected = False
    cleanup.use_smooth_shade = True
    apply_modifier_as_mesh(obj, cleanup)

    final_smooth = obj.modifiers.new(name="Lissage_Final_Construction", type="SMOOTH")
    final_smooth.factor = 0.22
    final_smooth.iterations = 3
    apply_modifier_as_mesh(obj, final_smooth)

    normalize_head_dimensions(obj)
    deform_continuous_features(obj)
    symmetrize_head(obj)
    smooth_object(obj)

    orbit_left = obj.vertex_groups.new(name="Region_Orbit_L")
    orbit_right = obj.vertex_groups.new(name="Region_Orbit_R")
    mouth = obj.vertex_groups.new(name="Region_Mouth")
    jaw = obj.vertex_groups.new(name="Region_Jaw")
    for vertex in obj.data.vertices:
        coordinate = vertex.co
        if ((coordinate.x + EYE_CENTER_X) / 0.027) ** 2 + ((coordinate.z - EYE_CENTER_Z) / 0.018) ** 2 <= 1.8:
            orbit_left.add([vertex.index], 1.0, "REPLACE")
        if ((coordinate.x - EYE_CENTER_X) / 0.027) ** 2 + ((coordinate.z - EYE_CENTER_Z) / 0.018) ** 2 <= 1.8:
            orbit_right.add([vertex.index], 1.0, "REPLACE")
        if (coordinate.x / 0.050) ** 2 + ((coordinate.z - 1.613) / 0.022) ** 2 <= 1.8:
            mouth.add([vertex.index], 1.0, "REPLACE")
        if coordinate.z <= 1.620:
            jaw.add([vertex.index], 1.0, "REPLACE")
    return obj


def create_uv_sphere(
    name: str,
    location: tuple[float, float, float],
    scale: tuple[float, float, float],
    material: bpy.types.Material,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Crée un globe oculaire ou un volume de contrôle séparé."""

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=location)
    obj = bpy.context.view_layer.objects.active
    if obj is None:
        raise RuntimeError(f"Blender n'a pas créé l'objet {name}.")
    obj.name = name
    for vertex in obj.data.vertices:
        vertex.co.x *= scale[0]
        vertex.co.y *= scale[1]
        vertex.co.z *= scale[2]
    obj.data.update()
    replace_material(obj, material)
    smooth_object(obj)
    link_object_to_collection(obj, collection)
    return obj


def create_poly_tube(
    name: str,
    points: Iterable[tuple[float, float, float]],
    radius: float,
    material: bpy.types.Material,
    collection: bpy.types.Collection,
    cyclic: bool = False,
) -> bpy.types.Object:
    """Crée directement un petit tube maillé le long d'une polyligne."""

    point_list = [Vector(point) for point in points]
    if len(point_list) < 2:
        raise ValueError(f"Le tube {name} exige au moins deux points.")

    radial_segments = 8
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []
    reference = Vector((0.0, 1.0, 0.0))

    for index, point in enumerate(point_list):
        if cyclic:
            previous = point_list[(index - 1) % len(point_list)]
            following = point_list[(index + 1) % len(point_list)]
        else:
            previous = point_list[max(0, index - 1)]
            following = point_list[min(len(point_list) - 1, index + 1)]
        tangent = (following - previous).normalized()
        basis_u = tangent.cross(reference)
        if basis_u.length <= 1e-8:
            reference = Vector((1.0, 0.0, 0.0))
            basis_u = tangent.cross(reference)
        basis_u.normalize()
        basis_v = tangent.cross(basis_u).normalized()
        for radial_index in range(radial_segments):
            angle = (2.0 * math.pi * radial_index) / radial_segments
            offset = (basis_u * math.cos(angle) + basis_v * math.sin(angle)) * radius
            vertices.append(tuple(point + offset))

    segment_count = len(point_list) if cyclic else len(point_list) - 1
    for point_index in range(segment_count):
        next_point = (point_index + 1) % len(point_list)
        ring_start = point_index * radial_segments
        next_ring_start = next_point * radial_segments
        for radial_index in range(radial_segments):
            next_radial = (radial_index + 1) % radial_segments
            faces.append(
                (
                    ring_start + radial_index,
                    next_ring_start + radial_index,
                    next_ring_start + next_radial,
                    ring_start + next_radial,
                )
            )

    if not cyclic:
        start_center = len(vertices)
        vertices.append(tuple(point_list[0]))
        end_center = len(vertices)
        vertices.append(tuple(point_list[-1]))
        last_ring_start = (len(point_list) - 1) * radial_segments
        for radial_index in range(radial_segments):
            next_radial = (radial_index + 1) % radial_segments
            faces.append((start_center, next_radial, radial_index))
            faces.append((end_center, last_ring_start + radial_index, last_ring_start + next_radial))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)
    smooth_object(obj)
    return obj


def create_eyelids(
    side_name: str,
    center_x: float,
    material: bpy.types.Material,
    collection: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Crée un masque annulaire de paupières enveloppant le globe."""

    segment_count = 48
    outer_radius_x = 0.023
    outer_radius_z = 0.013
    inner_radius_x = 0.015
    inner_radius_z = 0.0052
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []

    for segment_index in range(segment_count):
        angle = (2.0 * math.pi * segment_index) / segment_count
        vertices.append(
            (
                center_x + (outer_radius_x * math.cos(angle)),
                -0.0690,
                EYE_CENTER_Z + (outer_radius_z * math.sin(angle)),
            )
        )
    for segment_index in range(segment_count):
        angle = (2.0 * math.pi * segment_index) / segment_count
        vertices.append(
            (
                center_x + (inner_radius_x * math.cos(angle)),
                -0.0805,
                EYE_CENTER_Z + (inner_radius_z * math.sin(angle)),
            )
        )
    for segment_index in range(segment_count):
        next_segment = (segment_index + 1) % segment_count
        faces.append(
            (
                segment_index,
                next_segment,
                segment_count + next_segment,
                segment_count + segment_index,
            )
        )

    mesh = bpy.data.meshes.new(f"Eyelid_Mask_{side_name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update(calc_edges=True)
    mask = bpy.data.objects.new(f"Eyelid_Mask_{side_name}", mesh)
    collection.objects.link(mask)
    mask.data.materials.append(material)
    smooth_object(mask)
    mask.hide_render = True

    upper: list[tuple[float, float, float]] = []
    lower: list[tuple[float, float, float]] = []
    for index in range(17):
        factor = index / 16.0
        x = center_x - 0.015 + (0.030 * factor)
        sine = math.sin(math.pi * factor)
        upper.append((x, -0.0810, EYE_CENTER_Z + (0.0052 * sine)))
        lower.append((x, -0.0807, EYE_CENTER_Z - (0.0043 * sine)))
    eyelid_objects = [
        mask,
        create_poly_tube(f"Eyelid_Upper_{side_name}", upper, 0.00065, material, collection),
        create_poly_tube(f"Eyelid_Lower_{side_name}", lower, 0.00055, material, collection),
    ]
    for eyelid in eyelid_objects:
        eyelid.hide_render = True
    return eyelid_objects


def create_ear(
    side_name: str,
    sign: float,
    material: bpy.types.Material,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Crée une coque d'oreille sobre avec une conque centrale lisible."""

    segment_count = 48
    ring_count = 5
    center_z = 1.653
    center_y = 0.003
    vertices: list[tuple[float, float, float]] = [(sign * 0.078, center_y, center_z)]
    faces: list[tuple[int, ...]] = []

    for ring_index in range(1, ring_count + 1):
        radius_factor = ring_index / ring_count
        for segment_index in range(segment_count):
            angle = (2.0 * math.pi * segment_index) / segment_count
            sine = math.sin(angle)
            cosine = math.cos(angle)
            y = center_y + (0.016 * radius_factor * cosine)
            z = center_z + (0.031 * radius_factor * sine)
            z += 0.0030 * radius_factor * max(0.0, sine)
            shell = 0.078 + (0.0065 * radius_factor) + (0.0012 * math.cos(2.0 * angle))
            x = sign * shell
            vertices.append((x, y, z))

    first_ring = 1
    for segment_index in range(segment_count):
        next_segment = (segment_index + 1) % segment_count
        faces.append((0, first_ring + segment_index, first_ring + next_segment))
    for ring_index in range(ring_count - 1):
        ring_start = 1 + (ring_index * segment_count)
        next_ring_start = ring_start + segment_count
        for segment_index in range(segment_count):
            next_segment = (segment_index + 1) % segment_count
            faces.append(
                (
                    ring_start + segment_index,
                    next_ring_start + segment_index,
                    next_ring_start + next_segment,
                    ring_start + next_segment,
                )
            )

    front_vertex_count = len(vertices)
    front_faces = list(faces)
    vertices.extend(
        (x - (sign * 0.003), y, z)
        for x, y, z in list(vertices)
    )
    for face in front_faces:
        faces.append(tuple(front_vertex_count + vertex_index for vertex_index in reversed(face)))

    outer_ring_start = 1 + ((ring_count - 1) * segment_count)
    back_outer_ring_start = front_vertex_count + outer_ring_start
    for segment_index in range(segment_count):
        next_segment = (segment_index + 1) % segment_count
        faces.append(
            (
                outer_ring_start + segment_index,
                back_outer_ring_start + segment_index,
                back_outer_ring_start + next_segment,
                outer_ring_start + next_segment,
            )
        )

    mesh = bpy.data.meshes.new(f"Ear_{side_name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update(calc_edges=True)
    obj = bpy.data.objects.new(f"Ear_{side_name}", mesh)
    collection.objects.link(obj)
    obj.data.materials.append(material)

    smooth_object(obj)
    subdivision = obj.modifiers.new(name="Subdivision_Construction", type="SUBSURF")
    subdivision.levels = 1
    subdivision.render_levels = 1
    return obj


def ellipse_points(
    center_x: float,
    center_z: float,
    radius_x: float,
    radius_z: float,
    y: float,
    count: int = 40,
) -> list[tuple[float, float, float]]:
    """Échantillonne un guide elliptique fermé."""

    return [
        (
            center_x + (radius_x * math.cos((2.0 * math.pi * index) / count)),
            y,
            center_z + (radius_z * math.sin((2.0 * math.pi * index) / count)),
        )
        for index in range(count)
    ]


def create_guides(
    material: bpy.types.Material,
    collection: bpy.types.Collection,
) -> list[bpy.types.Object]:
    """Matérialise les boucles prévues pour la future retopologie faciale."""

    guides = [
        create_poly_tube(
            "GUIDE_Loop_Eye_L_01",
            ellipse_points(-EYE_CENTER_X, EYE_CENTER_Z, 0.020, 0.012, -0.107),
            0.00045,
            material,
            collection,
            cyclic=True,
        ),
        create_poly_tube(
            "GUIDE_Loop_Eye_R_01",
            ellipse_points(EYE_CENTER_X, EYE_CENTER_Z, 0.020, 0.012, -0.107),
            0.00045,
            material,
            collection,
            cyclic=True,
        ),
        create_poly_tube(
            "GUIDE_Loop_Mouth_01",
            ellipse_points(0.0, 1.613, 0.043, 0.016, -0.116),
            0.00045,
            material,
            collection,
            cyclic=True,
        ),
    ]
    for guide in guides:
        guide.hide_render = True
        guide.display_type = "WIRE"
    return guides


def create_mouth_seam(
    material: bpy.types.Material,
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Indique la fermeture neutre des lèvres sans ajouter de détail fin."""

    points = []
    for index in range(25):
        factor = index / 24.0
        x = -0.035 + (0.070 * factor)
        arch = 0.0011 * math.cos(math.pi * (factor - 0.5))
        points.append((x, -0.0940, 1.612 + arch))
    return create_poly_tube("Mouth_Seam", points, 0.00065, material, collection)


def point_camera(
    camera: bpy.types.Object,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
) -> None:
    """Oriente une caméra orthographique vers une cible."""

    camera.location = location
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_camera() -> bpy.types.Object:
    """Crée la caméra unique utilisée par toutes les vues de contrôle."""

    for camera in list(bpy.data.cameras):
        if camera.users == 0:
            bpy.data.cameras.remove(camera)
    camera = bpy.data.objects.get("Camera_Face_Construction")
    if camera is None:
        bpy.ops.object.camera_add(location=(0.0, -4.0, HEAD_CENTER_Z))
        camera = bpy.context.view_layer.objects.active
        if camera is None:
            raise RuntimeError("Blender n'a pas créé la caméra du visage.")
        camera.name = "Camera_Face_Construction"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.315
    camera.data.lens = 70.0
    bpy.context.scene.camera = camera
    return camera


def configure_lighting() -> None:
    """Installe un éclairage symétrique qui révèle les volumes sans effet flatteur."""

    for obj in list(bpy.context.scene.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    lights = (
        ("Face_Key", (-1.6, -2.4, 2.35), 430.0, 1.8),
        ("Face_Fill", (1.6, -2.2, 2.10), 260.0, 1.8),
        ("Face_Rim", (0.0, 1.8, 2.20), 360.0, 1.5),
        ("Face_Top", (0.0, -0.2, 3.0), 210.0, 1.4),
    )
    for name, location, energy, size in lights:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.view_layer.objects.active
        if light is None:
            raise RuntimeError(f"Blender n'a pas créé la lumière {name}.")
        light.name = f"Light_{name}"
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        direction = Vector((0.0, 0.0, HEAD_CENTER_Z)) - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    world = bpy.context.scene.world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.022, 0.025, 0.030, 1.0)
    background.inputs["Strength"].default_value = 0.22


def configure_rendering() -> None:
    """Fixe un rendu orthographique neutre et reproductible."""

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = False
    scene.view_settings.look = "AgX - Medium High Contrast"


def render_views(camera: bpy.types.Object, face_objects: set[str]) -> list[Path]:
    """Produit les cinq vues exigées avec la même caméra et le même éclairage."""

    hidden_states: dict[str, bool] = {}
    allowed = face_objects | {"Neck", "Torso_Blockout"}
    for obj in bpy.context.scene.objects:
        if obj.type not in {"MESH", "CURVE"}:
            continue
        hidden_states[obj.name] = obj.hide_render
        obj.hide_render = obj.name not in allowed

    views = (
        ("front", (0.0, -4.0, HEAD_CENTER_Z), (0.0, 0.0, HEAD_CENTER_Z), 0.315),
        ("left_profile", (-4.0, 0.0, HEAD_CENTER_Z), (0.0, 0.0, HEAD_CENTER_Z), 0.315),
        ("left_three_quarter", (-2.85, -2.85, HEAD_CENTER_Z + 0.004), (0.0, 0.0, HEAD_CENTER_Z), 0.315),
        ("right_three_quarter", (2.85, -2.85, HEAD_CENTER_Z + 0.004), (0.0, 0.0, HEAD_CENTER_Z), 0.315),
        ("jaw_inferior", (0.0, -3.4, 1.455), (0.0, 0.0, 1.635), 0.285),
    )
    outputs: list[Path] = []
    for suffix, location, target, ortho_scale in views:
        point_camera(camera, location, target)
        camera.data.ortho_scale = ortho_scale
        output_path = PREVIEW_ROOT / f"002_face_construction_v01_{suffix}.png"
        bpy.context.scene.render.filepath = str(output_path)
        bpy.ops.render.render(write_still=True)
        outputs.append(output_path)

    for name, hidden in hidden_states.items():
        bpy.data.objects[name].hide_render = hidden
    point_camera(camera, (0.0, -4.0, HEAD_CENTER_Z), (0.0, 0.0, HEAD_CENTER_Z))
    camera.data.ortho_scale = 0.315
    return outputs


def world_bounds(objects: Iterable[bpy.types.Object]) -> tuple[Vector, Vector]:
    """Calcule les limites mondiales d'un ensemble d'objets."""

    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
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


def write_metrics(
    source_hash: str,
    head: bpy.types.Object,
    ears: list[bpy.types.Object],
    eyes: list[bpy.types.Object],
    previews: list[Path],
) -> None:
    """Enregistre les mesures de construction et les limites d'interprétation."""

    head_minimum, head_maximum = world_bounds([head])
    total_minimum, total_maximum = world_bounds([head, *ears])
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    triangle_count = sum(
        max(1, len(polygon.vertices) - 2)
        for obj in mesh_objects
        for polygon in obj.data.polygons
    )
    payload = {
        "checkpoint": "002_face_construction_v01",
        "source_checkpoint": "001_proportions_v05",
        "source_sha256": source_hash,
        "output_sha256": sha256(OUTPUT_PATH),
        "stage": "formes primaires et secondaires",
        "symmetry": "initiale stricte sur l'axe X",
        "expression": "neutre",
        "projection": "orthographique",
        "camera_ortho_scale_m": 0.315,
        "render_resolution_px": [1000, 1000],
        "measurements_m": {
            "head_height": head_maximum.z - head_minimum.z,
            "cranial_width_excluding_ears": head_maximum.x - head_minimum.x,
            "total_width_including_ears": total_maximum.x - total_minimum.x,
            "total_depth_including_nose": head_maximum.y - head_minimum.y,
            "target_cranial_depth_excluding_nose": 0.196,
            "target_bizygomatic_width": 0.158,
            "target_jaw_width": 0.142,
            "eye_center_distance": EYE_CENTER_X * 2.0,
            "target_intercanthal_distance": 0.036,
            "target_mouth_width": 0.070,
            "target_nose_vertical_length": 0.061,
            "target_nose_projection_from_midface": 0.025,
            "ear_height": max(ear.dimensions.z for ear in ears),
            "eye_globe_diameter": max(eye.dimensions.x for eye in eyes),
        },
        "mesh_object_count": len(mesh_objects),
        "triangle_count_scene_construction": triangle_count,
        "face_vertex_groups": sorted(group.name for group in head.vertex_groups),
        "separate_eye_globes": [eye.name for eye in eyes],
        "rendered_views": [str(path) for path in previews],
        "limitations": [
            "La ressemblance reste provisoire faute de profil strict de 2003–2004.",
            "La topologie du volume de construction n'est pas la retopologie finale d'animation.",
            "Aucun détail tertiaire, cheveu, barbe, ride ou pore n'est présent.",
        ],
    }
    LOG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def show_render_in_blender() -> None:
    """Affiche le dernier contrôle dans l'interface visible de Blender."""

    render_result = bpy.data.images.get("Render Result")
    if render_result is None:
        return
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "IMAGE_EDITOR":
                area.spaces.active.image = render_result
                return
            if area.type == "VIEW_3D":
                area.type = "IMAGE_EDITOR"
                area.spaces.active.image = render_result
                return


if not SOURCE_PATH.is_file():
    raise FileNotFoundError(SOURCE_PATH)
if OUTPUT_PATH.exists() and not BRIDGE_COMMAND.get("replace_unvalidated_draft", False):
    raise FileExistsError(f"Le checkpoint existe déjà : {OUTPUT_PATH}")

PREVIEW_ROOT.mkdir(parents=True, exist_ok=True)
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
source_hash_before = sha256(SOURCE_PATH)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE_PATH), load_ui=True, use_scripts=False)

remove_object("Cranium")
remove_object("Jaw_Block")
face_collection = create_collection("Face_Construction_v01")
guide_collection = create_collection("Retopology_Guides")

neutral_material = make_material("MAT_Face_Construction_Neutral", (0.18, 0.20, 0.22, 1.0), 0.62)
eye_material = make_material("MAT_Eye_Construction_Neutral", (0.34, 0.36, 0.38, 1.0), 0.48)
seam_material = make_material("MAT_Mouth_Construction_Seam", (0.025, 0.028, 0.032, 1.0), 0.78)
guide_material = make_material("MAT_Retopology_Guide", (0.04, 0.72, 0.88, 1.0), 0.45)

body_material = bpy.data.materials.get("MAT_Blockout_Body")
if body_material is not None:
    body_material.diffuse_color = (0.16, 0.18, 0.20, 1.0)
    if body_material.use_nodes:
        principled = next(
            (node for node in body_material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"),
            None,
        )
        if principled is not None:
            principled.inputs["Base Color"].default_value = body_material.diffuse_color
            principled.inputs["Roughness"].default_value = 0.65

head = create_head(neutral_material, face_collection)
eyes = [
    create_uv_sphere("Eye_Globe_L", (-EYE_CENTER_X, -0.0670, EYE_CENTER_Z), (0.0127, 0.0127, 0.0118), eye_material, face_collection),
    create_uv_sphere("Eye_Globe_R", (EYE_CENTER_X, -0.0670, EYE_CENTER_Z), (0.0127, 0.0127, 0.0118), eye_material, face_collection),
]

face_objects: set[str] = {head.name, *(eye.name for eye in eyes)}
for side_name, center_x in (("L", -EYE_CENTER_X), ("R", EYE_CENTER_X)):
    create_eyelids(side_name, center_x, neutral_material, face_collection)

ears = [
    create_ear("L", -1.0, neutral_material, face_collection),
    create_ear("R", 1.0, neutral_material, face_collection),
]
face_objects.update(ear.name for ear in ears)
mouth_seam = create_mouth_seam(seam_material, face_collection)
face_objects.add(mouth_seam.name)
create_guides(guide_material, guide_collection)

configure_lighting()
camera = configure_camera()
configure_rendering()

scene = bpy.context.scene
scene["checkpoint"] = "002_face_construction_v01"
scene["source_checkpoint"] = "001_proportions_v05"
scene["proportions_reference_locked"] = True
scene["facial_stage"] = "Formes primaires et secondaires uniquement"
scene["likeness_status"] = "Provisoire — profil strict 2003–2004 requis avant affinage"
scene["expression"] = "Neutre"

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_PATH), check_existing=False)
source_hash_after = sha256(SOURCE_PATH)
if source_hash_after != source_hash_before:
    raise RuntimeError("Le hash de la v05 a changé pendant la création du visage.")

previews = render_views(camera, face_objects)
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_PATH), check_existing=False)
write_metrics(source_hash_before, head, ears, eyes, previews)
show_render_in_blender()

print(f"Checkpoint créé : {OUTPUT_PATH}")
print(f"v05 verrouillée : {source_hash_after}")
print(f"Mesures : {LOG_PATH}")
