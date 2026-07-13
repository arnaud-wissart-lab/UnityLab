# Compose la planche publique du premier visage de construction.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$previewRoot = Join-Path $projectRoot 'previews'
$metricsPath = Join-Path $projectRoot 'logs\002_face_construction_v01_metrics.json'
$boardPath = Join-Path $previewRoot '002_face_construction_v01_board.png'
$reportPath = Join-Path $projectRoot 'documentation\FACE_CONSTRUCTION_V01.md'
$metrics = Get-Content -Raw -LiteralPath $metricsPath | ConvertFrom-Json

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

function Format-Cm([double]$Meters) { return ('{0:N1} cm' -f ($Meters * 100.0)) }

$canvas = New-Object System.Drawing.Bitmap 3000, 2220
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(23, 25, 29))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$titleFont = New-Font 'Segoe UI' 42 ([System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Font 'Segoe UI' 22
$cellFont = New-Font 'Segoe UI' 24 ([System.Drawing.FontStyle]::Bold)
$measureFont = New-Font 'Segoe UI' 22
$smallFont = New-Font 'Segoe UI' 18

$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(186, 194, 204))
$cyanBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(68, 218, 226))
$yellowBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 205, 80))
$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(38, 41, 47))

$graphics.DrawString('ACHILLES — VISAGE DE CONSTRUCTION v01', $titleFont, $whiteBrush, 34, 22)
$graphics.DrawString('Formes primaires et secondaires • expression neutre • symétrie initiale • sans cheveux ni détails tertiaires', $subtitleFont, $mutedBrush, 38, 88)
$graphics.DrawString('Ressemblance provisoire : profil strict 2003–2004 requis avant affinage', $subtitleFont, $yellowBrush, 38, 122)

$cells = @(
    @{ Suffix = 'front'; Label = 'FACE ORTHOGRAPHIQUE'; X = 30; Y = 175 },
    @{ Suffix = 'left_profile'; Label = 'PROFIL GAUCHE'; X = 1020; Y = 175 },
    @{ Suffix = 'left_three_quarter'; Label = 'TROIS-QUARTS GAUCHE'; X = 2010; Y = 175 },
    @{ Suffix = 'right_three_quarter'; Label = 'TROIS-QUARTS DROIT'; X = 30; Y = 1170 },
    @{ Suffix = 'jaw_inferior'; Label = 'MÂCHOIRE — VUE INFÉRIEURE'; X = 1020; Y = 1170 }
)

foreach ($cell in $cells) {
    $graphics.FillRectangle($panelBrush, $cell.X, $cell.Y, 960, 960)
    $graphics.DrawString($cell.Label, $cellFont, $whiteBrush, ($cell.X + 18), ($cell.Y + 14))
    $path = Join-Path $previewRoot ('002_face_construction_v01_' + $cell.Suffix + '.png')
    $image = [System.Drawing.Image]::FromFile($path)
    try { Draw-FittedImage $graphics $image ($cell.X + 12) ($cell.Y + 58) 936 888 }
    finally { $image.Dispose() }
}

$panelX = 2010
$panelY = 1170
$graphics.FillRectangle($panelBrush, $panelX, $panelY, 960, 960)
$graphics.DrawString('MESURES DE CONSTRUCTION', $cellFont, $whiteBrush, ($panelX + 18), ($panelY + 14))

$measurements = $metrics.measurements_m
$rows = @(
    @('Hauteur tête', (Format-Cm $measurements.head_height)),
    @('Largeur crânienne', (Format-Cm $measurements.cranial_width_excluding_ears)),
    @('Largeur totale avec oreilles', (Format-Cm $measurements.total_width_including_ears)),
    @('Profondeur totale avec nez', (Format-Cm $measurements.total_depth_including_nose)),
    @('Largeur bizygomatique cible', (Format-Cm $measurements.target_bizygomatic_width)),
    @('Largeur mandibulaire cible', (Format-Cm $measurements.target_jaw_width)),
    @('Distance entre centres oculaires', (Format-Cm $measurements.eye_center_distance)),
    @('Distance intercanthale cible', (Format-Cm $measurements.target_intercanthal_distance)),
    @('Largeur de bouche cible', (Format-Cm $measurements.target_mouth_width)),
    @('Longueur verticale du nez', (Format-Cm $measurements.target_nose_vertical_length)),
    @('Projection du nez', (Format-Cm $measurements.target_nose_projection_from_midface)),
    @('Hauteur des oreilles', (Format-Cm $measurements.ear_height)),
    @('Diamètre des globes', (Format-Cm $measurements.eye_globe_diameter))
)

$lineY = $panelY + 66
foreach ($row in $rows) {
    $graphics.DrawString($row[0], $measureFont, $mutedBrush, ($panelX + 24), $lineY)
    $graphics.DrawString($row[1], $measureFont, $cyanBrush, ($panelX + 670), $lineY)
    $lineY += 51
}

$graphics.DrawString('STRUCTURE', $cellFont, $whiteBrush, ($panelX + 18), ($panelY + 754))
$notes = @(
    '• tête continue remeshée, non retopologisée',
    '• globes oculaires séparés',
    '• guides de boucles yeux et bouche présents',
    '• aucun détail tertiaire ni asymétrie',
    '• v05 conservée comme référence verrouillée'
)
$noteY = $panelY + 800
foreach ($note in $notes) {
    $graphics.DrawString($note, $smallFont, $mutedBrush, ($panelX + 28), $noteY)
    $noteY += 32
}

$canvas.Save($boardPath, [System.Drawing.Imaging.ImageFormat]::Png)

$report = @"
# Visage de construction — checkpoint 002 v01

Le checkpoint `002_face_construction_v01.blend` est dérivé de la v05 verrouillée sans modifier cette dernière. Il est limité aux formes primaires et secondaires, en expression neutre et avec une symétrie initiale stricte.

## Mesures

| Mesure | Valeur |
|---|---:|
| Hauteur de la tête | $(Format-Cm $measurements.head_height) |
| Largeur crânienne hors oreilles | $(Format-Cm $measurements.cranial_width_excluding_ears) |
| Largeur totale avec oreilles | $(Format-Cm $measurements.total_width_including_ears) |
| Profondeur totale avec le nez | $(Format-Cm $measurements.total_depth_including_nose) |
| Profondeur crânienne cible hors nez | $(Format-Cm $measurements.target_cranial_depth_excluding_nose) |
| Largeur bizygomatique cible | $(Format-Cm $measurements.target_bizygomatic_width) |
| Largeur mandibulaire cible | $(Format-Cm $measurements.target_jaw_width) |
| Distance entre les centres oculaires | $(Format-Cm $measurements.eye_center_distance) |
| Distance intercanthale cible | $(Format-Cm $measurements.target_intercanthal_distance) |
| Largeur de bouche cible | $(Format-Cm $measurements.target_mouth_width) |
| Longueur verticale du nez | $(Format-Cm $measurements.target_nose_vertical_length) |
| Projection du nez depuis le plan médio-facial | $(Format-Cm $measurements.target_nose_projection_from_midface) |
| Hauteur d'une oreille | $(Format-Cm $measurements.ear_height) |
| Diamètre d'un globe oculaire | $(Format-Cm $measurements.eye_globe_diameter) |

## Structure

- La tête est un maillage continu issu d'une enveloppe crânio-faciale profilée et d'une fusion voxel des volumes du nez et du museau.
- Les globes oculaires sont séparés.
- Les oreilles sont séparées à ce stade de construction.
- Les groupes `Region_Orbit_L`, `Region_Orbit_R`, `Region_Mouth` et `Region_Jaw` préparent les zones de retopologie.
- Des guides de futures boucles autour des yeux et de la bouche sont conservés dans la collection `Retopology_Guides` et masqués au rendu.
- Le checkpoint n'est pas destiné à l'export Unity : sa densité et sa topologie de remesh seront remplacées par une retopologie d'animation.

## Limites artistiques

- La ressemblance reste volontairement provisoire ; aucune ressemblance définitive n'est revendiquée.
- La référence stricte de profil correspondant approximativement à 2003–2004 manque toujours et demeure obligatoire avant l'affinage.
- Les paupières, les lèvres et les oreilles restent des structures de construction et devront être reprises lors du véritable maillage facial continu.
- Aucun cheveu, barbe, pore, ride, asymétrie ou détail tertiaire n'a été ajouté.

La comparaison avec les références protégées est conservée uniquement dans `source/references_private/002_face_reference_comparison_private.jpg` et n'est pas redistribuée.
"@
[System.IO.File]::WriteAllText($reportPath, $report, [System.Text.UTF8Encoding]::new($false))

$titleFont.Dispose()
$subtitleFont.Dispose()
$cellFont.Dispose()
$measureFont.Dispose()
$smallFont.Dispose()
$whiteBrush.Dispose()
$mutedBrush.Dispose()
$cyanBrush.Dispose()
$yellowBrush.Dispose()
$panelBrush.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output $boardPath
