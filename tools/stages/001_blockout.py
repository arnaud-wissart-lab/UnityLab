"""Crée le checkpoint 001 : blocage des proportions générales.

Cette étape construit volontairement des volumes simples et lisibles. Elle ne
constitue ni la topologie finale ni une tentative de ressemblance faciale.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(globals().get("PROJECT_ROOT", Path(__file__).resolve().parents[2]))
CHECKPOINT_PATH = ROOT / "source" / "checkpoints" / "001_proportions_v04.blend"
PREVIEW_ROOT = ROOT / "previews"
METRICS_PATH = ROOT / "logs" / "001_proportions_v04_metrics.json"


def clear_scene() -> None:
    """Supprime le contenu de la scène de démarrage."""

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.cameras,
        bpy.data.lights,
        bpy.data.materials,
    ):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


def make_material(name: str, color: tuple[float, float, float, float], roughness: float) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    material.use_nodes = True
    principled = material.node_tree.nodes.get("Principled BSDF")
    principled.inputs["Base Color"].default_value = color
    principled.inputs["Roughness"].default_value = roughness
    return material


def smooth_object(obj: bpy.types.Object) -> None:
    for polygon in obj.data.polygons:
        polygon.use_smooth = True


def add_ellipsoid(
    name: str,
    location: tuple[float, float, float],
    scale: tuple[float, float, float],
    material: bpy.types.Material,
    segments: int = 32,
    rings: int = 20,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        location=location,
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    smooth_object(obj)
    return obj


def add_tapered_segment(
    name: str,
    start: tuple[float, float, float],
    end: tuple[float, float, float],
    start_radius: float,
    end_radius: float,
    material: bpy.types.Material,
) -> bpy.types.Object:
    start_vector = Vector(start)
    end_vector = Vector(end)
    direction = end_vector - start_vector
    length = direction.length
    midpoint = (start_vector + end_vector) * 0.5

    bpy.ops.mesh.primitive_cone_add(
        vertices=24,
        radius1=start_radius,
        radius2=end_radius,
        depth=length,
        location=midpoint,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
    obj.rotation_mode = "XYZ"
    obj.data.materials.append(material)

    bevel = obj.modifiers.new(name="Adoucissement_Blockout", type="BEVEL")
    bevel.width = min(start_radius, end_radius) * 0.28
    bevel.segments = 3
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    smooth_object(obj)
    return obj


def add_anatomical_segment(
    name: str,
    start: tuple[float, float, float],
    end: tuple[float, float, float],
    start_radius: float,
    end_radius: float,
    material: bpy.types.Material,
    depth_ratio: float = 0.92,
) -> bpy.types.Object:
    """Crée un membre arrondi avec un léger renflement musculaire."""

    start_vector = Vector(start)
    end_vector = Vector(end)
    direction = end_vector - start_vector
    axis = direction.normalized()
    reference = Vector((1.0, 0.0, 0.0)) if abs(axis.z) > 0.9 else Vector((0.0, 0.0, 1.0))
    basis_u = axis.cross(reference).normalized()
    basis_v = axis.cross(basis_u).normalized()

    ring_count = 7
    radial_segments = 24
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []

    for ring_index in range(ring_count):
        t = ring_index / (ring_count - 1)
        base_radius = start_radius + ((end_radius - start_radius) * t)
        envelope = 0.70 + (0.30 * math.sin(math.pi * t))
        radius = base_radius * envelope
        center = start_vector.lerp(end_vector, t)
        for radial_index in range(radial_segments):
            angle = (2.0 * math.pi * radial_index) / radial_segments
            offset = (
                basis_u * math.cos(angle) * radius
                + basis_v * math.sin(angle) * radius * depth_ratio
            )
            vertices.append(tuple(center + offset))

    for ring_index in range(ring_count - 1):
        ring_start = ring_index * radial_segments
        next_ring_start = (ring_index + 1) * radial_segments
        for radial_index in range(radial_segments):
            next_radial = (radial_index + 1) % radial_segments
            faces.append(
                (
                    ring_start + radial_index,
                    ring_start + next_radial,
                    next_ring_start + next_radial,
                    next_ring_start + radial_index,
                )
            )

    start_cap = len(vertices)
    vertices.append(tuple(start_vector))
    end_cap = len(vertices)
    vertices.append(tuple(end_vector))
    last_ring_start = (ring_count - 1) * radial_segments
    for radial_index in range(radial_segments):
        next_radial = (radial_index + 1) % radial_segments
        faces.append((start_cap, next_radial, radial_index))
        faces.append((end_cap, last_ring_start + radial_index, last_ring_start + next_radial))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    smooth_object(obj)
    return obj


def add_torso(material: bpy.types.Material) -> bpy.types.Object:
    """Crée un torse athlétique continu avec une taille nettement marquée."""

    rings = (
        (0.96, 0.158, 0.112),
        (1.02, 0.166, 0.118),
        (1.10, 0.145, 0.105),
        (1.18, 0.152, 0.108),
        (1.29, 0.205, 0.128),
        (1.40, 0.242, 0.142),
        (1.49, 0.235, 0.138),
        (1.52, 0.170, 0.112),
    )
    radial_segments = 32
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, ...]] = []

    for z, radius_x, radius_y in rings:
        for radial_index in range(radial_segments):
            angle = (2.0 * math.pi * radial_index) / radial_segments
            vertices.append(
                (
                    math.cos(angle) * radius_x,
                    math.sin(angle) * radius_y,
                    z,
                )
            )

    for ring_index in range(len(rings) - 1):
        ring_start = ring_index * radial_segments
        next_ring_start = (ring_index + 1) * radial_segments
        for radial_index in range(radial_segments):
            next_radial = (radial_index + 1) % radial_segments
            faces.append(
                (
                    ring_start + radial_index,
                    ring_start + next_radial,
                    next_ring_start + next_radial,
                    next_ring_start + radial_index,
                )
            )

    bottom_cap = len(vertices)
    vertices.append((0.0, 0.0, rings[0][0]))
    top_cap = len(vertices)
    vertices.append((0.0, 0.0, rings[-1][0]))
    last_ring_start = (len(rings) - 1) * radial_segments
    for radial_index in range(radial_segments):
        next_radial = (radial_index + 1) % radial_segments
        faces.append((bottom_cap, next_radial, radial_index))
        faces.append((top_cap, last_ring_start + radial_index, last_ring_start + next_radial))

    mesh = bpy.data.meshes.new("Torso_Blockout_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Torso_Blockout", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    smooth_object(obj)
    return obj


def add_box(
    name: str,
    location: tuple[float, float, float],
    scale: tuple[float, float, float],
    material: bpy.types.Material,
    bevel_width: float = 0.02,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    bevel = obj.modifiers.new(name="Adoucissement_Blockout", type="BEVEL")
    bevel.width = bevel_width
    bevel.segments = 3
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=bevel.name)
    smooth_object(obj)
    return obj


def build_character(body_material: bpy.types.Material, accent_material: bpy.types.Material) -> None:
    """Construit une silhouette masculine athlétique de 1,80 m en pose T."""

    # Pieds et membres inférieurs.
    for side_name, x in (("L", -0.105), ("R", 0.105)):
        add_ellipsoid(
            f"Foot_{side_name}",
            (x, -0.055, 0.065),
            (0.082, 0.155, 0.065),
            body_material,
            segments=24,
            rings=14,
        )
        add_anatomical_segment(
            f"Calf_{side_name}",
            (x, 0.0, 0.105),
            (x, 0.0, 0.48),
            0.050,
            0.072,
            body_material,
            depth_ratio=1.05,
        )
        add_ellipsoid(
            f"Knee_{side_name}",
            (x, 0.0, 0.50),
            (0.076, 0.073, 0.082),
            body_material,
            segments=24,
            rings=14,
        )
        add_anatomical_segment(
            f"Thigh_{side_name}",
            (x, 0.0, 0.53),
            (x * 0.78, 0.0, 0.89),
            0.080,
            0.110,
            body_material,
            depth_ratio=1.10,
        )

    # Bassin, abdomen et cage thoracique forment un seul volume en V.
    add_ellipsoid("Pelvis", (0.0, 0.012, 0.90), (0.168, 0.122, 0.138), body_material)
    add_torso(body_material)

    # Cou et tête : volumes neutres, sans détails faciaux.
    add_anatomical_segment("Neck", (0.0, 0.0, 1.48), (0.0, 0.0, 1.59), 0.078, 0.071, body_material)
    add_ellipsoid("Cranium", (0.0, 0.005, 1.690), (0.103, 0.100, 0.110), body_material)
    add_box("Jaw_Block", (0.0, -0.010, 1.615), (0.080, 0.074, 0.060), body_material, bevel_width=0.029)

    # Épaules et membres supérieurs en pose T.
    shoulder_z = 1.47
    for side_name, sign in (("L", -1.0), ("R", 1.0)):
        shoulder_x = 0.235 * sign
        elbow_x = 0.500 * sign
        wrist_x = 0.730 * sign
        hand_x = 0.815 * sign

        add_ellipsoid(
            f"Deltoid_{side_name}",
            (shoulder_x, 0.0, shoulder_z),
            (0.090, 0.103, 0.102),
            body_material,
            segments=24,
            rings=14,
        )
        add_anatomical_segment(
            f"UpperArm_{side_name}",
            (shoulder_x, 0.0, shoulder_z),
            (elbow_x, 0.0, shoulder_z),
            0.084,
            0.064,
            body_material,
            depth_ratio=1.04,
        )
        add_ellipsoid(
            f"Elbow_{side_name}",
            (elbow_x, 0.0, shoulder_z),
            (0.073, 0.068, 0.070),
            body_material,
            segments=24,
            rings=14,
        )
        add_anatomical_segment(
            f"Forearm_{side_name}",
            (elbow_x, 0.0, shoulder_z),
            (wrist_x, 0.0, shoulder_z),
            0.065,
            0.046,
            body_material,
            depth_ratio=0.95,
        )
        add_ellipsoid(
            f"Hand_{side_name}",
            (hand_x, 0.0, shoulder_z),
            (0.085, 0.049, 0.038),
            body_material,
            segments=24,
            rings=12,
        )

    # Repères d'échelle à droite du personnage.
    add_box("ScaleBar", (1.075, 0.03, 0.9), (0.007, 0.012, 0.9), accent_material, bevel_width=0.002)
    for index, height in enumerate((0.0, 0.45, 0.90, 1.35, 1.80)):
        add_box(
            f"ScaleTick_{index}",
            (1.075, 0.03, max(height, 0.008)),
            (0.045 if index in (0, 2, 4) else 0.028, 0.014, 0.005),
            accent_material,
            bevel_width=0.001,
        )


def add_environment(ground_material: bpy.types.Material) -> None:
    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 0.0, -0.005))
    ground = bpy.context.object
    ground.name = "Ground_Checkpoint"
    ground.data.materials.append(ground_material)

    world = bpy.context.scene.world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.025, 0.032, 0.043, 1.0)
    background.inputs["Strength"].default_value = 0.35

    lights = (
        ("Key", (3.8, -4.2, 4.8), 1100.0, 4.0),
        ("Fill", (-4.0, -2.0, 3.0), 650.0, 5.0),
        ("Rim", (2.0, 3.5, 4.0), 950.0, 3.0),
    )
    for name, location, energy, size in lights:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = f"Light_{name}"
        light.data.energy = energy
        light.data.shape = "DISK"
        light.data.size = size
        direction = Vector((0.0, 0.0, 1.05)) - light.location
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera() -> bpy.types.Object:
    bpy.ops.object.camera_add(location=(0.0, -5.0, 0.95))
    camera = bpy.context.object
    camera.name = "Camera_Checkpoint"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.72
    bpy.context.scene.camera = camera
    return camera


def point_camera(camera: bpy.types.Object, location: tuple[float, float, float], target: tuple[float, float, float]) -> None:
    camera.location = location
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def configure_rendering() -> None:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100


def render_views(camera: bpy.types.Object) -> list[str]:
    views = (
        ("front", (0.0, -5.0, 0.95), (0.0, 0.0, 0.95)),
        ("profile", (5.0, 0.0, 0.95), (0.0, 0.0, 0.95)),
        ("three_quarter", (3.65, -3.65, 1.02), (0.0, 0.0, 0.98)),
    )
    outputs: list[str] = []
    for view_name, location, target in views:
        point_camera(camera, location, target)
        scale_objects = [obj for obj in bpy.context.scene.objects if obj.name.startswith("Scale")]
        for scale_object in scale_objects:
            scale_object.hide_render = view_name == "profile"
        output_path = PREVIEW_ROOT / f"001_proportions_v04_{view_name}.png"
        bpy.context.scene.render.filepath = str(output_path)
        bpy.ops.render.render(write_still=True)
        outputs.append(str(output_path))
    return outputs


def write_metrics(previews: list[str]) -> None:
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    triangle_count = sum(
        max(1, len(polygon.vertices) - 2)
        for obj in mesh_objects
        for polygon in obj.data.polygons
    )
    payload = {
        "checkpoint": "001_proportions_v04",
        "height_m": 1.8,
        "reference_pose": "T",
        "mesh_object_count": len(mesh_objects),
        "triangles_blockout": triangle_count,
        "materials": sorted({slot.material.name for obj in mesh_objects for slot in obj.material_slots if slot.material}),
        "previews": previews,
        "notes": [
            "Volumes de blocage uniquement.",
            "Topologie, visage et articulations non définitifs.",
        ],
    }
    METRICS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def show_render_in_blender() -> None:
    render_result = bpy.data.images.get("Render Result")
    if render_result is None:
        return
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.type = "IMAGE_EDITOR"
                area.spaces.active.image = render_result
                return


PREVIEW_ROOT.mkdir(parents=True, exist_ok=True)
CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)

clear_scene()
body_material = make_material("MAT_Blockout_Body", (0.48, 0.24, 0.14, 1.0), 0.58)
accent_material = make_material("MAT_Blockout_Scale", (0.92, 0.55, 0.08, 1.0), 0.42)
ground_material = make_material("MAT_Blockout_Ground", (0.055, 0.065, 0.082, 1.0), 0.82)

build_character(body_material, accent_material)
add_environment(ground_material)
camera = add_camera()
configure_rendering()

bpy.context.scene["checkpoint"] = "001_proportions_v04"
bpy.context.scene["target_height_m"] = 1.8
bpy.context.scene["artistic_status"] = "À valider avant le visage détaillé"

bpy.ops.wm.save_as_mainfile(filepath=str(CHECKPOINT_PATH), check_existing=False)
preview_paths = render_views(camera)
write_metrics(preview_paths)
bpy.ops.wm.save_as_mainfile(filepath=str(CHECKPOINT_PATH), check_existing=False)
show_render_in_blender()

print(f"Checkpoint créé : {CHECKPOINT_PATH}")
