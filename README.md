# UnityLab

Laboratoire Unity contenant actuellement la production reproductible d'un personnage de jeu vidéo inspiré d'Achille dans *Troie*.

## État actuel

Les proportions générales sont verrouillées et le travail se trouve au premier checkpoint de construction faciale :

- `001_proportions_v04.blend` : source de comparaison conservée intacte ;
- `001_proportions_v05.blend` : référence définitive des proportions générales ;
- `002_face_construction_v01.blend` : premier visage de construction en attente de validation artistique ;
- planches orthographiques et comparatives dans `previews` ;
- mesures et contrôles techniques dans `documentation` et `logs` ;
- scripts Blender et scripts de composition reproductibles dans `tools`.

Le visage affiné reste bloqué jusqu'à l'obtention d'une référence stricte de profil correspondant approximativement à 2003–2004. Le corps final, le costume, les textures, le rig, les animations et l'intégration Unity ne sont pas encore commencés ou validés.

## Reproduction

L'environnement utilisé est documenté dans `documentation/ENVIRONMENT.md`. Blender 5.1 est piloté par des scripts Python locaux, sans extension externe ni serveur réseau.

Git LFS est requis pour récupérer et publier les fichiers `.blend`, `.fbx` et les futures textures maîtres du dossier `textures`.

## Références artistiques

Les photographies et photogrammes utilisés comme références visuelles sont protégés et réservés au travail local. Le dossier `source/references_private` est volontairement exclu du dépôt et ne doit jamais être redistribué.
