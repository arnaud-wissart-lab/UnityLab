# Environnement de production

## Blender

- Exécutable : `C:\Program Files\Blender Foundation\Blender 5.1\blender.exe`
- Version vérifiée : Blender 5.1.2
- GPU détecté : NVIDIA GeForce RTX 4090, 24 564 Mio de VRAM
- Pilote NVIDIA détecté : 610.74

Blender est utilisé nativement sous Windows. Aucun changement du `PATH` et aucune installation complémentaire ne sont nécessaires.

## Unity

- Unity Hub : 3.19.5
- Éditeur : Unity 6000.5.3f1
- Exécutable : `C:\Program Files\Unity\Hub\Editor\6000.5.3f1\Editor\Unity.exe`

Le projet de validation Unity sera créé seulement après stabilisation du modèle, du rig et des premiers exports FBX.

## Mode de pilotage Blender

Computer Use n'étant pas disponible sous Windows dans l'EEE, Blender est piloté par des scripts Python locaux. Le pont `tools/blender_bridge.py` surveille uniquement le dossier local `tools/bridge_commands`. Il n'ouvre aucun port réseau et ne télécharge aucune dépendance.
