# Visage de construction — checkpoint 002 v02

Le checkpoint `002_face_construction_v02.blend` remplace la méthode expérimentale de la v01 par une fondation anatomique et topologique MPFB 2.0.16. La v01 reste intacte et sert uniquement de comparaison de méthode.

## Portée artistique

Cette version travaille les formes primaires et secondaires : crâne, front, arcades, orbites, pommettes, maxillaire, mandibule, menton, museau facial, nez, oreilles et raccord tête-cou. L'expression est neutre et la construction reste symétrique. Aucun pore, ride, barbe, cheveu ou détail tertiaire n'est présent.

La cible visuelle reste Brad Pitt dans *Troie*, mais la ressemblance n'est pas déclarée validée. Une référence stricte de profil datant approximativement de 2003–2004 reste nécessaire avant l'affinage.

## Mesures

| Mesure | Valeur |
|---|---:|
| Hauteur du corps | 1,800 m |
| Envergure anatomique | 1,800 m |
| Hauteur de tête sculptée | 23,7 cm |
| Largeur crânienne avec oreilles | 17,7 cm |
| Profondeur de tête | 22,2 cm |
| Distance entre centres oculaires | 6,3 cm |
| Diamètre des globes | 2,5 cm |

## Topologie

| Élément | Valeur |
|---|---:|
| Sommets de base | 13 380 |
| Quadrilatères de base | 13 378 |
| Triangles natifs | 0 |
| N-gones natifs | 0 |
| Triangles de base après triangulation | 26 756 |
| Quadrilatères avec subdivision de rendu niveau 2 | 214 048 |
| Triangles avec subdivision de rendu niveau 2 | 428 096 |
| Pôles de valence 3 | 164 |
| Pôles de valence 5 | 156 |
| Pôles de valence 6 ou plus | 0 |

Les principaux pôles sont concentrés autour des contours orbitaires, des ailes du nez, des commissures des lèvres, des raccords zygomatiques et de l'implantation des oreilles. La base ne contient aucun sommet isolé, aucune face dégénérée, aucun triangle ni n-gone.

## Structure du fichier

- `00_SOURCE_MPFB_LOCKED` : source MPFB avec morphes, masquée et verrouillée comme provenance ;
- `01_BASE_TOPOLOGY_LOCKED` : base anatomique cuite sans auxiliaires ;
- `02_FACE_CONSTRUCTION` : copie sculptée avec `Basis` et `Achilles_PrimarySculpt_v02` ;
- `03_EYE_GLOBES` : globes séparés partiellement insérés ;
- `90_CAMERAS_AND_LIGHTS` : caméra orthographique et éclairage de contrôle.

La subdivision est non destructive. Aucun voxel remesh n'a été utilisé et aucune action d'animation parasite n'est enregistrée.

## Provenance et licences

MPFB 2.0.16 provient de la plateforme officielle Blender Extensions. Son code est sous GPL-3.0-or-later et ses actifs intégrés, dont la base et les cibles morphologiques, sont sous CC0-1.0. Aucun pack externe de vêtements, coiffures, textures, poses ou expressions n'a été installé.

Les textes de licence et l'audit sont conservés dans `documentation/licenses`. Les références photographiques privées ne sont ni intégrées au fichier Blender ni publiées dans les aperçus publics.

## Validation

Statut technique : **ok**. Le rapport complet est disponible dans `logs/002_face_construction_v02_validation.json`.

## Limites restantes

- ressemblance non validée artistiquement ;
- profil strict 2003–2004 manquant ;
- aucune asymétrie tertiaire ;
- aucune texture, cheveu, barbe ou microstructure ;
- cette subdivision de construction n'est pas le futur LOD0 Unity.
