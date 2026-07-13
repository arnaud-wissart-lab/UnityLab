# Compose la planche publique du visage de construction v02.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$previewRoot = Join-Path $projectRoot 'previews'
$metricsPath = Join-Path $projectRoot 'logs\002_face_construction_v02_metrics.json'
$validationPath = Join-Path $projectRoot 'logs\002_face_construction_v02_validation.json'
$boardPath = Join-Path $previewRoot '002_face_construction_v02_board.png'
$reportPath = Join-Path $projectRoot 'documentation\FACE_CONSTRUCTION_V02.md'
$metrics = Get-Content -Raw -LiteralPath $metricsPath | ConvertFrom-Json
$validation = Get-Content -Raw -LiteralPath $validationPath | ConvertFrom-Json

function New-Font([string]$Name, [float]$Size, [System.Drawing.FontStyle]$Style = [System.Drawing.FontStyle]::Regular) {
    return New-Object System.Drawing.Font $Name, $Size, $Style
}

function Draw-FittedImage($Graphics, $Image, [int]$X, [int]$Y, [int]$Width, [int]$Height) {
    $scale = [math]::Min($Width / $Image.Width, $Height / $Image.Height)
    $drawWidth = [int]($Image.Width * $scale)
    $drawHeight = [int]($Image.Height * $scale)
    $drawX = $X + [int](($Width - $drawWidth) / 2)
    $drawY = $Y + [int](($Height - $drawHeight) / 2)
    $Graphics.DrawImage($Image, $drawX, $drawY, $drawWidth, $drawHeight)
}

function Draw-Cell($Graphics, [string]$Suffix, [string]$Label, [int]$X, [int]$Y, $PanelBrush, $LabelFont, $WhiteBrush) {
    $Graphics.FillRectangle($PanelBrush, $X, $Y, 965, 950)
    $Graphics.DrawString($Label, $LabelFont, $WhiteBrush, ($X + 18), ($Y + 13))
    $path = Join-Path $previewRoot ('002_face_construction_v02_' + $Suffix + '.png')
    $image = [System.Drawing.Image]::FromFile($path)
    try { Draw-FittedImage $Graphics $image ($X + 10) ($Y + 55) 945 885 }
    finally { $image.Dispose() }
}

function Format-Cm([double]$Meters) { return ('{0:N1} cm' -f ($Meters * 100.0)) }
function Format-M([double]$Meters) { return ('{0:N3} m' -f $Meters) }
function Format-Int([double]$Value) { return ('{0:N0}' -f $Value) }

$canvas = New-Object System.Drawing.Bitmap 4000, 3160
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(21, 23, 27))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

$titleFont = New-Font 'Segoe UI' 42 ([System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Font 'Segoe UI' 21
$labelFont = New-Font 'Segoe UI' 22 ([System.Drawing.FontStyle]::Bold)
$measureFont = New-Font 'Segoe UI' 19
$smallFont = New-Font 'Segoe UI' 16

$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(186, 194, 204))
$cyanBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(68, 218, 226))
$yellowBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 205, 80))
$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(37, 40, 46))

$graphics.DrawString('ACHILLES — VISAGE DE CONSTRUCTION v02', $titleFont, $whiteBrush, 28, 18)
$graphics.DrawString('Base anatomique MPFB • quadrilatères conservés • expression neutre • subdivision non destructive', $subtitleFont, $mutedBrush, 32, 78)
$graphics.DrawString('Formes primaires et secondaires uniquement — ressemblance non validée sans profil strict 2003–2004', $subtitleFont, $yellowBrush, 32, 116)

$x = @(25, 1020, 2015, 3010)
$y = @(175, 1170, 2165)

Draw-Cell $graphics 'front' 'FACE ORTHOGRAPHIQUE' $x[0] $y[0] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'left_profile' 'PROFIL GAUCHE' $x[1] $y[0] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'right_profile' 'PROFIL DROIT' $x[2] $y[0] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'left_three_quarter' 'TROIS-QUARTS GAUCHE' $x[3] $y[0] $panelBrush $labelFont $whiteBrush

Draw-Cell $graphics 'right_three_quarter' 'TROIS-QUARTS DROIT' $x[0] $y[1] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'top' 'VUE SUPÉRIEURE DU CRÂNE' $x[1] $y[1] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'jaw_inferior' 'VUE INFÉRIEURE DE LA MÂCHOIRE' $x[2] $y[1] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'silhouette_front' 'SILHOUETTE NOIRE' $x[3] $y[1] $panelBrush $labelFont $whiteBrush

Draw-Cell $graphics 'orbits_without_eyes' 'ORBITE SANS GLOBES' $x[0] $y[2] $panelBrush $labelFont $whiteBrush
Draw-Cell $graphics 'wireframe' 'MAILLAGE DE BASE — WIREFRAME' $x[1] $y[2] $panelBrush $labelFont $whiteBrush

# Comparaison publique v01/v02, sans aucune photographie privée.
$compareX = $x[2]
$compareY = $y[2]
$graphics.FillRectangle($panelBrush, $compareX, $compareY, 965, 950)
$graphics.DrawString('COMPARAISON v01 EXPÉRIMENTALE / v02', $labelFont, $whiteBrush, ($compareX + 18), ($compareY + 13))
$v01Path = Join-Path $previewRoot '002_face_construction_v01_front.png'
$v02Path = Join-Path $previewRoot '002_face_construction_v02_front.png'
$v01 = [System.Drawing.Image]::FromFile($v01Path)
$v02 = [System.Drawing.Image]::FromFile($v02Path)
try {
    Draw-FittedImage $graphics $v01 ($compareX + 12) ($compareY + 86) 455 800
    Draw-FittedImage $graphics $v02 ($compareX + 498) ($compareY + 86) 455 800
}
finally {
    $v01.Dispose()
    $v02.Dispose()
}
$graphics.DrawString('v01 — volumes/remesh', $smallFont, $yellowBrush, ($compareX + 118), ($compareY + 895))
$graphics.DrawString('v02 — base quad MPFB', $smallFont, $cyanBrush, ($compareX + 607), ($compareY + 895))

# Synthèse technique.
$panelX = $x[3]
$panelY = $y[2]
$graphics.FillRectangle($panelBrush, $panelX, $panelY, 965, 950)
$graphics.DrawString('MESURES ET TOPOLOGIE', $labelFont, $whiteBrush, ($panelX + 18), ($panelY + 13))
$measurements = $metrics.measurements_m
$base = $metrics.base_topology
$subdiv = $metrics.subdivided_topology
$poles = $metrics.poles
$rows = @(
    @('Hauteur du corps', (Format-M $measurements.body_height)),
    @('Envergure anatomique', (Format-M $measurements.anatomical_wingspan)),
    @('Hauteur de tête sculptée', (Format-Cm $measurements.head_height_estimate)),
    @('Largeur crânienne avec oreilles', (Format-Cm $measurements.cranial_width_including_ears)),
    @('Profondeur de tête', (Format-Cm $measurements.head_depth)),
    @('Distance entre centres oculaires', (Format-Cm $measurements.eye_center_distance)),
    @('Quadrilatères de base', (Format-Int $base.quads)),
    @('Triangles de base après conversion', (Format-Int $base.triangles_after_triangulation)),
    @('Triangles avec subdivision niveau 2', (Format-Int $subdiv.triangles_after_triangulation)),
    @('Triangles / n-gones natifs', ('{0} / {1}' -f $base.triangles, $base.ngons)),
    @('Pôles valence 3 / 5', ('{0} / {1}' -f $poles.valence_3, $poles.valence_5))
)
$lineY = $panelY + 70
foreach ($row in $rows) {
    $graphics.DrawString($row[0], $measureFont, $mutedBrush, ($panelX + 22), $lineY)
    $graphics.DrawString($row[1], $measureFont, $cyanBrush, ($panelX + 650), $lineY)
    $lineY += 48
}

$graphics.DrawString('PROVENANCE ET LIMITES', $labelFont, $whiteBrush, ($panelX + 18), ($panelY + 620))
$notes = @(
    '• MPFB 2.0.16 officiel — actifs CC0-1.0',
    '• aucun pack externe installé ou intégré',
    '• base, sculpture et subdivision conservées séparément',
    '• aucune référence photographique intégrée',
    '• v01 conservée comme checkpoint expérimental',
    '• détails tertiaires, cheveux et asymétrie absents',
    '• validation technique : ' + $validation.status
)
$noteY = $panelY + 674
foreach ($note in $notes) {
    $graphics.DrawString($note, $smallFont, $mutedBrush, ($panelX + 28), $noteY)
    $noteY += 35
}

$canvas.Save($boardPath, [System.Drawing.Imaging.ImageFormat]::Png)

$report = @"
# Visage de construction — checkpoint 002 v02

Le checkpoint ``002_face_construction_v02.blend`` remplace la méthode expérimentale de la v01 par une fondation anatomique et topologique MPFB 2.0.16. La v01 reste intacte et sert uniquement de comparaison de méthode.

## Portée artistique

Cette version travaille les formes primaires et secondaires : crâne, front, arcades, orbites, pommettes, maxillaire, mandibule, menton, museau facial, nez, oreilles et raccord tête-cou. L'expression est neutre et la construction reste symétrique. Aucun pore, ride, barbe, cheveu ou détail tertiaire n'est présent.

La cible visuelle reste Brad Pitt dans *Troie*, mais la ressemblance n'est pas déclarée validée. Une référence stricte de profil datant approximativement de 2003–2004 reste nécessaire avant l'affinage.

## Mesures

| Mesure | Valeur |
|---|---:|
| Hauteur du corps | $(Format-M $measurements.body_height) |
| Envergure anatomique | $(Format-M $measurements.anatomical_wingspan) |
| Hauteur de tête sculptée | $(Format-Cm $measurements.head_height_estimate) |
| Largeur crânienne avec oreilles | $(Format-Cm $measurements.cranial_width_including_ears) |
| Profondeur de tête | $(Format-Cm $measurements.head_depth) |
| Distance entre centres oculaires | $(Format-Cm $measurements.eye_center_distance) |
| Diamètre des globes | $(Format-Cm $measurements.eye_globe_diameter) |

## Topologie

| Élément | Valeur |
|---|---:|
| Sommets de base | $(Format-Int $base.vertices) |
| Quadrilatères de base | $(Format-Int $base.quads) |
| Triangles natifs | $(Format-Int $base.triangles) |
| N-gones natifs | $(Format-Int $base.ngons) |
| Triangles de base après triangulation | $(Format-Int $base.triangles_after_triangulation) |
| Quadrilatères avec subdivision de rendu niveau 2 | $(Format-Int $subdiv.quads) |
| Triangles avec subdivision de rendu niveau 2 | $(Format-Int $subdiv.triangles_after_triangulation) |
| Pôles de valence 3 | $(Format-Int $poles.valence_3) |
| Pôles de valence 5 | $(Format-Int $poles.valence_5) |
| Pôles de valence 6 ou plus | $(Format-Int $poles.valence_6_or_more) |

Les principaux pôles sont concentrés autour des contours orbitaires, des ailes du nez, des commissures des lèvres, des raccords zygomatiques et de l'implantation des oreilles. La base ne contient aucun sommet isolé, aucune face dégénérée, aucun triangle ni n-gone.

## Structure du fichier

- ``00_SOURCE_MPFB_LOCKED`` : source MPFB avec morphes, masquée et verrouillée comme provenance ;
- ``01_BASE_TOPOLOGY_LOCKED`` : base anatomique cuite sans auxiliaires ;
- ``02_FACE_CONSTRUCTION`` : copie sculptée avec ``Basis`` et ``Achilles_PrimarySculpt_v02`` ;
- ``03_EYE_GLOBES`` : globes séparés partiellement insérés ;
- ``90_CAMERAS_AND_LIGHTS`` : caméra orthographique et éclairage de contrôle.

La subdivision est non destructive. Aucun voxel remesh n'a été utilisé et aucune action d'animation parasite n'est enregistrée.

## Provenance et licences

MPFB 2.0.16 provient de la plateforme officielle Blender Extensions. Son code est sous GPL-3.0-or-later et ses actifs intégrés, dont la base et les cibles morphologiques, sont sous CC0-1.0. Aucun pack externe de vêtements, coiffures, textures, poses ou expressions n'a été installé.

Les textes de licence et l'audit sont conservés dans ``documentation/licenses``. Les références photographiques privées ne sont ni intégrées au fichier Blender ni publiées dans les aperçus publics.

## Validation

Statut technique : **$($validation.status)**. Le rapport complet est disponible dans ``logs/002_face_construction_v02_validation.json``.

## Limites restantes

- ressemblance non validée artistiquement ;
- profil strict 2003–2004 manquant ;
- aucune asymétrie tertiaire ;
- aucune texture, cheveu, barbe ou microstructure ;
- cette subdivision de construction n'est pas le futur LOD0 Unity.
"@
Set-Content -LiteralPath $reportPath -Value $report -Encoding utf8

$canvas.Dispose()
$graphics.Dispose()
$titleFont.Dispose()
$subtitleFont.Dispose()
$labelFont.Dispose()
$measureFont.Dispose()
$smallFont.Dispose()
$whiteBrush.Dispose()
$mutedBrush.Dispose()
$cyanBrush.Dispose()
$yellowBrush.Dispose()
$panelBrush.Dispose()

Write-Output $boardPath
Write-Output $reportPath
