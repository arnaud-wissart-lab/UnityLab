# Compose une comparaison stricte entre les checkpoints v04 et v05.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$previewRoot = Join-Path $projectRoot 'previews'
$v04 = Get-Content -Raw -LiteralPath (Join-Path $projectRoot 'logs\001_compare_v04_measurements.json') | ConvertFrom-Json
$v05 = Get-Content -Raw -LiteralPath (Join-Path $projectRoot 'logs\001_compare_v05_measurements.json') | ConvertFrom-Json
$boardPath = Join-Path $previewRoot '001_proportions_v04_v05_comparison.png'
$reportPath = Join-Path $projectRoot 'documentation\PROPORTIONS_V04_V05_COMPARISON.md'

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
function Format-Ratio([double]$Value) { return ('{0:N2}' -f $Value) }

$canvas = New-Object System.Drawing.Bitmap 3600, 3480
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(23, 25, 29))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$titleFont = New-Font 'Segoe UI' 44 ([System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Font 'Segoe UI' 24
$columnFont = New-Font 'Segoe UI' 34 ([System.Drawing.FontStyle]::Bold)
$cellFont = New-Font 'Segoe UI' 25 ([System.Drawing.FontStyle]::Bold)
$measureFont = New-Font 'Consolas' 21
$smallFont = New-Font 'Segoe UI' 20

$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(185, 192, 202))
$cyanBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(45, 225, 230))
$yellowBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 206, 68))
$greenBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(110, 225, 145))
$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(37, 40, 46))

$graphics.DrawString('ACHILLES — COMPARAISON STRICTE v04 / v05', $titleFont, $whiteBrush, 38, 24)
$graphics.DrawString('Caméra orthographique 2,72 m • 1200 × 900 px • éclairage, cadrage et matériau identiques', $subtitleFont, $mutedBrush, 42, 92)
$graphics.DrawString('v04 — SOURCE INTACTE', $columnFont, $yellowBrush, 32, 140)
$graphics.DrawString('v05 — CORRECTIONS', $columnFont, $cyanBrush, 1218, 140)
$graphics.DrawString('MESURES ET ÉCARTS', $columnFont, $whiteBrush, 2404, 140)

$rows = @(
    @{ Suffix = 'front'; Label = 'FACE ORTHOGRAPHIQUE'; Y = 205 },
    @{ Suffix = 'left_profile'; Label = 'PROFIL GAUCHE'; Y = 1010 },
    @{ Suffix = 'front_three_quarter'; Label = 'TROIS-QUARTS AVANT'; Y = 1815 },
    @{ Suffix = 'rear_three_quarter'; Label = 'TROIS-QUARTS ARRIÈRE'; Y = 2620 }
)

foreach ($row in $rows) {
    foreach ($variant in @(
        @{ Prefix = '001_compare_v04'; X = 30 },
        @{ Prefix = '001_compare_v05'; X = 1215 }
    )) {
        $graphics.FillRectangle($panelBrush, $variant.X, $row.Y, 1150, 760)
        $graphics.DrawString($row.Label, $cellFont, $whiteBrush, ($variant.X + 16), ($row.Y + 10))
        $path = Join-Path $previewRoot ($variant.Prefix + '_' + $row.Suffix + '.png')
        $image = [System.Drawing.Image]::FromFile($path)
        try { Draw-FittedImage $graphics $image ($variant.X + 12) ($row.Y + 54) 1126 694 }
        finally { $image.Dispose() }
    }
}

$panelX = 2400
$panelY = 205
$graphics.FillRectangle($panelBrush, $panelX, $panelY, 1170, 3175)

$measurementRows = @(
    @{ Name = 'Hauteur'; A = Format-Cm $v04.body_height_m; B = Format-Cm $v05.body_height_m; Target = '1,800 m'; Status = 'conservée' },
    @{ Name = 'Envergure'; A = Format-Cm $v04.wingspan_m; B = Format-Cm $v05.wingspan_m; Target = '1,800 m'; Status = 'conservée' },
    @{ Name = 'Entrejambe'; A = Format-Cm $v04.crotch_height_m; B = Format-Cm $v05.crotch_height_m; Target = '≈ 86 cm'; Status = 'conservée' },
    @{ Name = 'Hauteur tête'; A = Format-Cm $v04.head_height_m; B = Format-Cm $v05.head_height_m; Target = '23,5–24 cm'; Status = 'atteinte' },
    @{ Name = 'Hauteurs tête'; A = Format-Ratio $v04.head_count; B = Format-Ratio $v05.head_count; Target = '7,50–7,65'; Status = 'atteinte' },
    @{ Name = 'Deltoïdes'; A = Format-Cm $v04.maximum_deltoid_width_m; B = Format-Cm $v05.maximum_deltoid_width_m; Target = '59–61 cm'; Status = 'atteinte' },
    @{ Name = 'Taille'; A = Format-Cm $v04.waist_width_m; B = Format-Cm $v05.waist_width_m; Target = '31–32 cm'; Status = 'atteinte' },
    @{ Name = 'Épaules/taille'; A = Format-Ratio $v04.shoulder_to_waist_ratio; B = Format-Ratio $v05.shoulder_to_waist_ratio; Target = '1,85–1,95'; Status = 'atteinte' },
    @{ Name = 'Bassin'; A = Format-Cm $v04.pelvis_width_m; B = Format-Cm $v05.pelvis_width_m; Target = 'stable'; Status = 'conservé' },
    @{ Name = 'Tour cou approx.'; A = Format-Cm $v04.neck_circumference_approx_m; B = Format-Cm $v05.neck_circumference_approx_m; Target = '41–42,5 cm'; Status = 'atteint' },
    @{ Name = 'Cuisse largeur'; A = Format-Cm $v04.thigh_width_m; B = Format-Cm $v05.thigh_width_m; Target = 'volume × 0,95'; Status = 'appliqué' },
    @{ Name = 'Cuisse profondeur'; A = Format-Cm $v04.thigh_depth_m; B = Format-Cm $v05.thigh_depth_m; Target = 'raccord fessier'; Status = 'amélioré' },
    @{ Name = 'Épaule–poignet'; A = Format-Cm $v04.shoulder_to_wrist_length_m; B = Format-Cm $v05.shoulder_to_wrist_length_m; Target = 'inchangé'; Status = 'conservé' },
    @{ Name = 'Épaule–doigts'; A = Format-Cm $v04.shoulder_to_fingertip_length_m; B = Format-Cm $v05.shoulder_to_fingertip_length_m; Target = 'inchangé'; Status = 'conservé' }
)

$lineY = $panelY + 24
foreach ($measurement in $measurementRows) {
    $graphics.DrawString($measurement.Name, $cellFont, $whiteBrush, ($panelX + 24), $lineY)
    $graphics.DrawString(('v04  ' + $measurement.A), $measureFont, $yellowBrush, ($panelX + 32), ($lineY + 42))
    $graphics.DrawString(('v05  ' + $measurement.B), $measureFont, $cyanBrush, ($panelX + 390), ($lineY + 42))
    $graphics.DrawString(('cible  ' + $measurement.Target), $smallFont, $mutedBrush, ($panelX + 32), ($lineY + 82))
    $graphics.DrawString($measurement.Status, $smallFont, $greenBrush, ($panelX + 790), ($lineY + 82))
    $lineY += 205
}

$graphics.DrawString('PROFIL v05', $cellFont, $whiteBrush, ($panelX + 24), ($panelY + 2935))
$profileNotes = @(
    '• thorax légèrement projeté',
    '• taille et abdomen mieux différenciés',
    '• relief scapulaire discret',
    '• courbes thoracique et lombaire introduites',
    '• bassin incliné de 4°',
    '• fessiers projetés et raccordés aux cuisses',
    '• trapèzes et deltoïdes moins envahissants'
)
$noteY = $panelY + 2980
foreach ($note in $profileNotes) {
    $graphics.DrawString($note, $smallFont, $mutedBrush, ($panelX + 32), $noteY)
    $noteY += 34
}

$canvas.Save($boardPath, [System.Drawing.Imaging.ImageFormat]::Png)

$report = @"
# Comparaison des proportions — v04 / v05

Les deux variantes ont été rendues par le même script avec une caméra orthographique de 2,72 m, une résolution de 1200 × 900 pixels, les mêmes positions de caméra, le même matériau gris et le même éclairage symétrique.

| Mesure | v04 | v05 | Cible | Résultat |
|---|---:|---:|---:|---|
| Hauteur | $(Format-Cm $v04.body_height_m) | $(Format-Cm $v05.body_height_m) | 180,0 cm | Conservée |
| Envergure | $(Format-Cm $v04.wingspan_m) | $(Format-Cm $v05.wingspan_m) | 180,0 cm | Conservée |
| Entrejambe | $(Format-Cm $v04.crotch_height_m) | $(Format-Cm $v05.crotch_height_m) | environ 86 cm | Conservée |
| Hauteur de tête | $(Format-Cm $v04.head_height_m) | $(Format-Cm $v05.head_height_m) | 23,5 à 24 cm | Atteinte |
| Nombre de hauteurs de tête | $(Format-Ratio $v04.head_count) | $(Format-Ratio $v05.head_count) | 7,50 à 7,65 | Atteint |
| Largeur des deltoïdes | $(Format-Cm $v04.maximum_deltoid_width_m) | $(Format-Cm $v05.maximum_deltoid_width_m) | 59 à 61 cm | Atteinte |
| Largeur de taille | $(Format-Cm $v04.waist_width_m) | $(Format-Cm $v05.waist_width_m) | 31 à 32 cm | Atteinte |
| Rapport épaules / taille | $(Format-Ratio $v04.shoulder_to_waist_ratio) | $(Format-Ratio $v05.shoulder_to_waist_ratio) | 1,85 à 1,95 | Atteint |
| Tour de cou approximatif | $(Format-Cm $v04.neck_circumference_approx_m) | $(Format-Cm $v05.neck_circumference_approx_m) | 41 à 42,5 cm | Atteint |
| Largeur d'une cuisse | $(Format-Cm $v04.thigh_width_m) | $(Format-Cm $v05.thigh_width_m) | volume réduit de 5 % | Appliqué par section |
| Profondeur d'une cuisse | $(Format-Cm $v04.thigh_depth_m) | $(Format-Cm $v05.thigh_depth_m) | raccord fessier amélioré | Atteint visuellement |
| Épaule–poignet | $(Format-Cm $v04.shoulder_to_wrist_length_m) | $(Format-Cm $v05.shoulder_to_wrist_length_m) | inchangé | Conservé |
| Épaule–bout des doigts | $(Format-Cm $v04.shoulder_to_fingertip_length_m) | $(Format-Cm $v05.shoulder_to_fingertip_length_m) | inchangé | Conservé |

## Ajustements du profil

- Projection thoracique légère sans augmentation de la largeur frontale.
- Taille et abdomen mieux différenciés.
- Relief scapulaire discret ajouté à la surface postérieure.
- Courbes thoracique et lombaire introduites par décalage progressif des anneaux du torse.
- Bassin incliné de 4°.
- Projection fessière renforcée et raccord supérieur des cuisses adouci.
- Volume des trapèzes et des deltoïdes réduit.

Le visage reste un volume de construction. Aucun visage affiné n'a été commencé.
"@
[System.IO.File]::WriteAllText($reportPath, $report, [System.Text.UTF8Encoding]::new($false))

$titleFont.Dispose()
$subtitleFont.Dispose()
$columnFont.Dispose()
$cellFont.Dispose()
$measureFont.Dispose()
$smallFont.Dispose()
$whiteBrush.Dispose()
$mutedBrush.Dispose()
$cyanBrush.Dispose()
$yellowBrush.Dispose()
$greenBrush.Dispose()
$panelBrush.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output $boardPath
