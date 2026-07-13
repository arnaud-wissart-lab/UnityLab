"""Affiche une image du projet dans une zone de l’interface Blender."""

from __future__ import annotations

from pathlib import Path

import bpy


ROOT = Path(globals().get("PROJECT_ROOT", Path(__file__).resolve().parent.parent))
COMMAND = globals().get("BRIDGE_COMMAND", {})


def main() -> None:
    """Charge l’image demandée et remplace une vue 3D par un éditeur d’image."""

    relative_path = Path(COMMAND["image"])
    image_path = (ROOT / relative_path).resolve()
    if ROOT not in image_path.parents or not image_path.is_file():
        raise FileNotFoundError(image_path)

    image = bpy.data.images.load(str(image_path), check_existing=True)
    windows = list(bpy.context.window_manager.windows)
    if not windows:
        raise RuntimeError("Aucune fenêtre Blender visible n’est disponible.")
    areas = [area for window in windows for area in window.screen.areas]
    area = next((candidate for candidate in areas if candidate.type == "VIEW_3D"), None)
    if area is None:
        area = max(areas, key=lambda candidate: candidate.width * candidate.height)
    area.type = "IMAGE_EDITOR"
    area.spaces.active.image = image
    print(f"Image affichée dans Blender : {image_path}")


main()
