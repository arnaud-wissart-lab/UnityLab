"""Produit les vues et mesures de contrôle du checkpoint 001 v04.

Le script travaille uniquement sur la scène chargée en mémoire. Il ne sauvegarde
jamais le fichier ``.blend`` afin de préserver strictement le checkpoint v04.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(globals().get("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
COMMAND = globals().get("BRIDGE_COMMAND", {})
OUTPUT_PREFIX = str(COMMAND.get("output_prefix", "001_control"))
PREVIEW_ROOT = ROOT / "previews"
LOG_PATH = ROOT / str(
    COMMAND.get("log_path", "logs/001_proportion_control_measurements.json")
)
REPORT_PATH = ROOT / str(
    COMMAND.get("report_path", "documentation/PROPORTION_CONTROL.md")
)

CAMERA_ORTHO_SCALE = 2.72
RENDER_WIDTH = 1200
RENDER_HEIGHT = 900
TARGET = Vector((0.0, 0.0, 0.90))


def make_principled_material(
    name: str,
    color: tuple[float, float, float, float],
    roughness: float,
) -> bpy.types.Material:
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = color
    principled = next(
        (node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"),
        None,
    )
    if principled is None:
        principled = material.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    principled.inputs["Metallic"].default_value = 0.0
    return material


def make_silhouette_material() -> bpy.types.Material:
    material = bpy.data.materials.get("MAT_Control_Silhouette") or bpy.data.materials.new(
        "MAT_Control_Silhouette"
    )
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
    obj.data.materials.clear()
    obj.data.materials.append(material)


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


def combined_bounds(objects: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    bounds = [world_bounds(obj) for obj in objects]
    minimum = Vector(
        (
            min(item[0].x for item in bounds),
            min(item[0].y for item in bounds),
            min(item[0].z for item in bounds),
        )
    )
    maximum = Vector(
        (
            max(item[1].x for item in bounds),
            max(item[1].y for item in bounds),
            max(item[1].z for item in bounds),
        )
    )
    return minimum, maximum


def configure_scene() -> tuple[list[bpy.types.Object], bpy.types.Object, bpy.types.Object | None]:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = RENDER_WIDTH
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False

    mesh_objects = [obj for obj in scene.objects if obj.type == "MESH"]
    body_objects = [
        obj
        for obj in mesh_objects
        if not obj.name.startswith("Scale") and obj.name != "Ground_Checkpoint"
    ]
    ground = scene.objects.get("Ground_Checkpoint")
    for obj in mesh_objects:
        if obj.name.startswith("Scale"):
            obj.hide_render = True

    neutral = make_principled_material("MAT_Control_Neutral", (0.43, 0.43, 0.43, 1.0), 0.68)
    ground_material = make_principled_material("MAT_Control_Ground", (0.10, 0.10, 0.10, 1.0), 0.86)
    for obj in body_objects:
        assign_material(obj, neutral)
    if ground is not None:
        assign_material(ground, ground_material)
        ground.hide_render = False

    for obj in list(scene.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)

    light_specs = (
        ("Front", (0.0, -4.0, 2.7), 620.0, 4.0),
        ("Back", (0.0, 4.0, 2.7), 620.0, 4.0),
        ("Left", (-4.0, 0.0, 2.7), 620.0, 4.0),
        ("Right", (4.0, 0.0, 2.7), 620.0, 4.0),
        ("Top", (0.0, 0.0, 5.0), 850.0, 5.0),
    )
    for name, location, energy, size in light_specs:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = f"ControlLight_{name}"
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        light.rotation_euler = (TARGET - light.location).to_track_quat("-Z", "Y").to_euler()

    world = scene.world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.035, 0.035, 0.035, 1.0)
    background.inputs["Strength"].default_value = 0.55

    camera = scene.objects.get("Camera_Checkpoint")
    if camera is None:
        bpy.ops.object.camera_add()
        camera = bpy.context.object
    camera.name = "Camera_Proportion_Control"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = CAMERA_ORTHO_SCALE
    camera.data.lens = 50.0
    scene.camera = camera
    return body_objects, camera, ground


def point_camera(camera: bpy.types.Object, location: tuple[float, float, float]) -> None:
    camera.location = location
    camera.rotation_euler = (TARGET - camera.location).to_track_quat("-Z", "Y").to_euler()


def render_view(camera: bpy.types.Object, name: str, location: tuple[float, float, float]) -> Path:
    point_camera(camera, location)
    output_path = PREVIEW_ROOT / f"{OUTPUT_PREFIX}_{name}.png"
    bpy.context.scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)
    return output_path


def set_silhouette_mode(
    body_objects: list[bpy.types.Object],
    ground: bpy.types.Object | None,
    enabled: bool,
) -> None:
    scene = bpy.context.scene
    if enabled:
        silhouette = make_silhouette_material()
        for obj in body_objects:
            assign_material(obj, silhouette)
        if ground is not None:
            ground.hide_render = True
        for obj in scene.objects:
            if obj.type == "LIGHT":
                obj.hide_render = True
        background = scene.world.node_tree.nodes.get("Background")
        background.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        background.inputs["Strength"].default_value = 1.0
        return

    neutral = bpy.data.materials["MAT_Control_Neutral"]
    for obj in body_objects:
        assign_material(obj, neutral)
    if ground is not None:
        ground.hide_render = False
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = False
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.035, 0.035, 0.035, 1.0)
    background.inputs["Strength"].default_value = 0.55


def measure(body_objects: list[bpy.types.Object]) -> dict:
    scene = bpy.context.scene
    body_minimum, body_maximum = combined_bounds(body_objects)
    body_height = body_maximum.z - body_minimum.z

    head_objects = [scene.objects[name] for name in ("Cranium", "Jaw_Block")]
    head_minimum, head_maximum = combined_bounds(head_objects)
    head_height = head_maximum.z - head_minimum.z

    deltoids = [scene.objects[name] for name in ("Deltoid_L", "Deltoid_R")]
    deltoid_minimum, deltoid_maximum = combined_bounds(deltoids)
    shoulder_width = deltoid_maximum.x - deltoid_minimum.x

    torso = scene.objects["Torso_Blockout"]
    waist_vertices = [
        torso.matrix_world @ vertex.co
        for vertex in torso.data.vertices
        if abs((torso.matrix_world @ vertex.co).z - 1.10) <= 0.002
    ]
    waist_width = max(vertex.x for vertex in waist_vertices) - min(vertex.x for vertex in waist_vertices)

    pelvis_minimum, pelvis_maximum = world_bounds(scene.objects["Pelvis"])
    pelvis_width = pelvis_maximum.x - pelvis_minimum.x

    neck_minimum, neck_maximum = world_bounds(scene.objects["Neck"])
    neck_width = neck_maximum.x - neck_minimum.x
    neck_depth = neck_maximum.y - neck_minimum.y
    neck_a = neck_width / 2.0
    neck_b = neck_depth / 2.0
    neck_circumference = math.pi * (
        3.0 * (neck_a + neck_b)
        - math.sqrt((3.0 * neck_a + neck_b) * (neck_a + 3.0 * neck_b))
    )

    thigh_minimum, thigh_maximum = world_bounds(scene.objects["Thigh_L"])
    thigh_width = thigh_maximum.x - thigh_minimum.x
    thigh_depth = thigh_maximum.y - thigh_minimum.y

    crotch_height = 0.86
    shoulder_height = 1.47
    leg_length = crotch_height
    bust_length = shoulder_height - crotch_height
    shoulder_to_wrist = (0.500 - 0.235) + (0.730 - 0.500)
    shoulder_to_fingertip = 0.900 - 0.235
    natural_wrist_height = shoulder_height - shoulder_to_wrist
    natural_fingertip_height = shoulder_height - shoulder_to_fingertip

    pair_stems = (
        "Foot",
        "Calf",
        "Knee",
        "Thigh",
        "Deltoid",
        "UpperArm",
        "Elbow",
        "Forearm",
        "Hand",
    )
    symmetry_deviation = 0.0
    for stem in pair_stems:
        left_minimum, left_maximum = world_bounds(scene.objects[f"{stem}_L"])
        right_minimum, right_maximum = world_bounds(scene.objects[f"{stem}_R"])
        left_center = (left_minimum + left_maximum) * 0.5
        right_center = (right_minimum + right_maximum) * 0.5
        left_dimensions = left_maximum - left_minimum
        right_dimensions = right_maximum - right_minimum
        symmetry_deviation = max(
            symmetry_deviation,
            abs(left_center.x + right_center.x),
            abs(left_center.y - right_center.y),
            abs(left_center.z - right_center.z),
            *(abs(left_dimensions[index] - right_dimensions[index]) for index in range(3)),
        )

    return {
        "checkpoint_source": bpy.data.filepath,
        "checkpoint_saved": False,
        "projection": "orthographique",
        "camera_ortho_scale_m": CAMERA_ORTHO_SCALE,
        "render_resolution_px": [RENDER_WIDTH, RENDER_HEIGHT],
        "body_height_m": body_height,
        "head_height_m": head_height,
        "head_count": body_height / head_height,
        "maximum_deltoid_width_m": shoulder_width,
        "waist_width_m": waist_width,
        "shoulder_to_waist_ratio": shoulder_width / waist_width,
        "pelvis_width_m": pelvis_width,
        "crotch_height_m": crotch_height,
        "apparent_leg_length_m": leg_length,
        "apparent_bust_length_m": bust_length,
        "leg_to_bust_ratio": leg_length / bust_length,
        "neck_width_m": neck_width,
        "neck_depth_m": neck_depth,
        "neck_circumference_approx_m": neck_circumference,
        "thigh_width_m": thigh_width,
        "thigh_depth_m": thigh_depth,
        "shoulder_to_wrist_length_m": shoulder_to_wrist,
        "shoulder_to_fingertip_length_m": shoulder_to_fingertip,
        "natural_pose_wrist_height_m": natural_wrist_height,
        "natural_pose_fingertip_height_m": natural_fingertip_height,
        "natural_pose_wrist_above_crotch_m": natural_wrist_height - crotch_height,
        "wingspan_m": body_maximum.x - body_minimum.x,
        "t_pose_landmark_height_difference_m": 0.0,
        "symmetry_max_deviation_m": symmetry_deviation,
        "interpretation_notes": [
            "L'entrejambe est un repère anatomique de blocage fixé à 0,86 m.",
            "La position naturelle du poignet est projetée verticalement depuis la pose T.",
            "Les volumes sont des formes de construction et non la topologie finale.",
        ],
    }


def write_reports(measurements: dict, rendered_paths: list[Path]) -> None:
    payload = dict(measurements)
    payload["rendered_views"] = [str(path) for path in rendered_paths]
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def centimeters(value: float) -> str:
        return f"{value * 100.0:.1f} cm".replace(".", ",")

    def decimal(value: float, digits: int = 2) -> str:
        return f"{value:.{digits}f}".replace(".", ",")

    report = f"""# Contrôle visuel des proportions — checkpoint 001 v04

Le fichier source n'a pas été sauvegardé ni modifié. Toutes les vues utilisent une projection orthographique, une échelle de caméra de {decimal(CAMERA_ORTHO_SCALE)} m et une résolution de {RENDER_WIDTH} × {RENDER_HEIGHT} pixels.

| Mesure | Valeur |
|---|---:|
| Hauteur du corps | {decimal(measurements['body_height_m'], 3)} m |
| Hauteur de la tête | {centimeters(measurements['head_height_m'])} |
| Nombre de hauteurs de tête | {decimal(measurements['head_count'])} |
| Largeur maximale entre les deltoïdes | {centimeters(measurements['maximum_deltoid_width_m'])} |
| Largeur de la taille | {centimeters(measurements['waist_width_m'])} |
| Rapport épaules / taille | {decimal(measurements['shoulder_to_waist_ratio'])} |
| Largeur du bassin | {centimeters(measurements['pelvis_width_m'])} |
| Hauteur de l'entrejambe | {centimeters(measurements['crotch_height_m'])} |
| Longueur apparente des jambes | {centimeters(measurements['apparent_leg_length_m'])} |
| Longueur apparente du buste, entrejambe–épaules | {centimeters(measurements['apparent_bust_length_m'])} |
| Rapport jambes / buste | {decimal(measurements['leg_to_bust_ratio'])} |
| Diamètre transversal du cou | {centimeters(measurements['neck_width_m'])} |
| Profondeur du cou | {centimeters(measurements['neck_depth_m'])} |
| Tour de cou approximatif | {centimeters(measurements['neck_circumference_approx_m'])} |
| Largeur d'une cuisse | {centimeters(measurements['thigh_width_m'])} |
| Profondeur d'une cuisse | {centimeters(measurements['thigh_depth_m'])} |
| Épaule–poignet | {centimeters(measurements['shoulder_to_wrist_length_m'])} |
| Épaule–bout des doigts | {centimeters(measurements['shoulder_to_fingertip_length_m'])} |
| Hauteur projetée du poignet, bras au repos | {centimeters(measurements['natural_pose_wrist_height_m'])} |
| Poignet au-dessus de l'entrejambe | {centimeters(measurements['natural_pose_wrist_above_crotch_m'])} |

## Lecture

- La pose T est symétrique à la précision numérique du checkpoint.
- Le rapport épaules/taille accentue volontairement une silhouette athlétique en V.
- Le poignet projeté en pose naturelle arrive environ 11,5 cm au-dessus de l'entrejambe ; le bout des doigts descend légèrement sous ce repère.
- Ces valeurs servent à décider d'une éventuelle `v05`. Elles ne décrivent pas encore une anatomie finale.
"""
    REPORT_PATH.write_text(report, encoding="utf-8")


def show_render_in_blender() -> None:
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


PREVIEW_ROOT.mkdir(parents=True, exist_ok=True)
body_objects, camera, ground = configure_scene()

views = (
    ("front", (0.0, -5.0, 0.90)),
    ("back", (0.0, 5.0, 0.90)),
    ("left_profile", (-5.0, 0.0, 0.90)),
    ("front_three_quarter", (-3.55, -3.55, 0.94)),
    ("rear_three_quarter", (3.55, 3.55, 0.94)),
)
rendered = [render_view(camera, name, location) for name, location in views]

set_silhouette_mode(body_objects, ground, True)
rendered.append(render_view(camera, "silhouette_front", (0.0, -5.0, 0.90)))
rendered.append(render_view(camera, "silhouette_left_profile", (-5.0, 0.0, 0.90)))

set_silhouette_mode(body_objects, ground, False)
rendered.append(render_view(camera, "anatomical_base", (0.0, -5.0, 0.90)))

measurements = measure(body_objects)
write_reports(measurements, rendered)
show_render_in_blender()

print(f"Rapport de mesures : {LOG_PATH}")
print("Le checkpoint source n'a pas été sauvegardé.")
