# Provenance et audit de MPFB 2.0.16

Date de l’audit : 13 juillet 2026

## Source officielle

- Extension : MPFB 2.0.16.
- Éditeur : MakeHuman Community, mainteneur Joel Palmius.
- Publication : 13 juin 2026.
- Dépôt officiel : <https://github.com/makehumancommunity/mpfb2>.
- Tag : `v2.0.16`.
- Commit du tag : `f47e9a1bb57a02ec3a33089bfe9e19f85bbf70ec`.
- Plateforme officielle : <https://extensions.blender.org/add-ons/mpfb/>.
- Paquet contrôlé : `add-on-mpfb-v2.0.16.zip`.
- Taille contrôlée : 44 978 070 octets.
- SHA-256 contrôlé : `b5cdc8b08147e0c6463e4faa01147491b13a0b062f73415363f029debd11c934`.

Le paquet a été téléchargé depuis Blender Extensions. Son empreinte correspond à celle encodée dans l’URL de téléchargement officielle.

## Compatibilité Blender

La page Blender Extensions déclare MPFB 2.0.16 compatible avec « Blender 4.2 LTS and newer ». Le manifeste embarqué indique :

```toml
blender_version_min = "4.2.0"
```

Il ne déclare aucune version maximale. Blender 5.1.2 satisfait donc la plage officiellement annoncée. Le chargement et la création d’une base ont aussi été validés localement avant toute exploitation artistique.

## Licences

- Code de l’extension : GNU GPL 3.0 ou version ultérieure.
- Actifs intégrés, notamment le maillage de base, les cibles morphologiques, les données de rig et les métadonnées de maillage : Creative Commons CC0 1.0 Universal.
- Sorties : le fichier `LICENSE.md` officiel indique que l’équipe MakeHuman ne revendique aucun droit sur les exports, fichiers de modèle sauvegardés, rendus ou captures produits avec MPFB.

Les textes officiels non modifiés sont conservés dans ce dossier :

- `MPFB2_2.0.16_LICENSE.md` ;
- `MPFB2_2.0.16_LICENSE.CODE.md` ;
- `MPFB2_2.0.16_LICENSE.ASSETS.md`.

La licence CC0 permet l’adaptation et l’intégration des actifs dans un jeu Unity, y compris commercial. Elle ne règle toutefois pas les droits distincts liés à l’image d’une personne réelle. Les photographies de référence restent privées et ne sont pas redistribuées.

## Périmètre d’installation

Seule l’extension MPFB 2.0.16 est autorisée. Aucun pack externe de vêtements, de coiffures, de textures, d’expressions ou de poses ne doit être installé pour ce checkpoint. Le maillage de base et les cibles morphologiques embarqués dans l’extension sont les seuls actifs MPFB nécessaires à la fondation anatomique.

## Contrôle local sous Blender 5.1.2

Le test reproductible `tools/test_mpfb_compatibility.py` a confirmé :

- l’installation et l’activation de MPFB 2.0.16, build `20260613` ;
- la création d’une base masculine neutre depuis les seuls actifs embarqués ;
- 19 158 sommets, 18 486 faces, toutes en quadrilatères ;
- aucun triangle et aucun n-gone dans la base créée ;
- l’accès en ligne désactivé ;
- aucun pack externe installé pour le test.

Le rapport machine est conservé dans `logs/mpfb_2.0.16_blender_5.1.2_compatibility.json`.

Blender a émis un `SyntaxWarning` non bloquant dans `services/jsoncall.py` à propos d’une séquence d’échappement. L’initialisation de MPFB et la création du maillage ont néanmoins abouti sans exception.
