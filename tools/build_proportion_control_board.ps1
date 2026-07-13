# Compose une planche de contrôle unique à partir des rendus orthographiques.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$previewRoot = Join-Path $projectRoot 'previews'
$measurementPath = Join-Path $projectRoot 'logs\001_proportion_control_measurements.json'
$boardPath = Join-Path $previewRoot '001_proportion_control_board.png'
$anatomicalPath = Join-Path $previewRoot '001_control_anatomical_markers.png'
$measurements = Get-Content -Raw -LiteralPath $measurementPath | ConvertFrom-Json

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

function Format-Centimeters([double]$Meters) {
    return ('{0:N1} cm' -f ($Meters * 100.0))
}

# Vue anatomique annotée, construite sur le même rendu orthographique frontal.
$frontPath = Join-Path $previewRoot '001_control_anatomical_base.png'
$frontImage = [System.Drawing.Image]::FromFile($frontPath)
$anatomical = New-Object System.Drawing.Bitmap $frontImage.Width, $frontImage.Height
$anatomicalGraphics = [System.Drawing.Graphics]::FromImage($anatomical)
$anatomicalGraphics.DrawImage($frontImage, 0, 0, $frontImage.Width, $frontImage.Height)
$anatomicalGraphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$cyan = [System.Drawing.Color]::FromArgb(45, 225, 230)
$yellow = [System.Drawing.Color]::FromArgb(255, 206, 68)
$cyanPen = New-Object System.Drawing.Pen $cyan, 4
$yellowPen = New-Object System.Drawing.Pen $yellow, 4
$cyanBrush = New-Object System.Drawing.SolidBrush $cyan
$yellowBrush = New-Object System.Drawing.SolidBrush $yellow
$annotationFont = New-Font 'Segoe UI' 17 ([System.Drawing.FontStyle]::Bold)

$orthoScale = [double]$measurements.camera_ortho_scale_m
$verticalScale = $orthoScale * ($frontImage.Height / $frontImage.Width)
function World-X([double]$Value) { return [int](($frontImage.Width / 2.0) + (($Value / $orthoScale) * $frontImage.Width)) }
function World-Z([double]$Value) { return [int](($frontImage.Height / 2.0) - ((($Value - 0.90) / $verticalScale) * $frontImage.Height)) }

$landmarks = @(
    @{ Z = 1.80; Label = 'Sommet 1,800 m'; Pen = $yellowPen; Brush = $yellowBrush },
    @{ Z = 1.555; Label = 'Base tête'; Pen = $cyanPen; Brush = $cyanBrush },
    @{ Z = 1.10; Label = 'Taille'; Pen = $cyanPen; Brush = $cyanBrush },
    @{ Z = 0.86; Label = 'Entrejambe'; Pen = $yellowPen; Brush = $yellowBrush },
    @{ Z = 0.50; Label = 'Genoux'; Pen = $cyanPen; Brush = $cyanBrush },
    @{ Z = 0.00; Label = 'Sol'; Pen = $yellowPen; Brush = $yellowBrush }
)
foreach ($landmark in $landmarks) {
    $y = World-Z $landmark.Z
    $anatomicalGraphics.DrawLine($landmark.Pen, 330, $y, 870, $y)
    $anatomicalGraphics.DrawString($landmark.Label, $annotationFont, $landmark.Brush, 880, ($y - 14))
}

function Draw-WidthBracket([double]$HalfWidth, [double]$Z, [string]$Label, $Pen, $Brush) {
    $left = World-X (-$HalfWidth)
    $right = World-X $HalfWidth
    $y = World-Z $Z
    $anatomicalGraphics.DrawLine($Pen, $left, $y, $right, $y)
    $anatomicalGraphics.DrawLine($Pen, $left, ($y - 12), $left, ($y + 12))
    $anatomicalGraphics.DrawLine($Pen, $right, ($y - 12), $right, ($y + 12))
    $anatomicalGraphics.DrawString($Label, $annotationFont, $Brush, 22, ($y - 13))
}

Draw-WidthBracket ($measurements.maximum_deltoid_width_m / 2.0) 1.42 ('Deltoïdes ' + (Format-Centimeters $measurements.maximum_deltoid_width_m)) $yellowPen $yellowBrush
Draw-WidthBracket ($measurements.waist_width_m / 2.0) 1.10 ('Taille ' + (Format-Centimeters $measurements.waist_width_m)) $cyanPen $cyanBrush
Draw-WidthBracket ($measurements.pelvis_width_m / 2.0) 0.93 ('Bassin ' + (Format-Centimeters $measurements.pelvis_width_m)) $cyanPen $cyanBrush

$anatomical.Save($anatomicalPath, [System.Drawing.Imaging.ImageFormat]::Png)
$annotationFont.Dispose()
$cyanPen.Dispose()
$yellowPen.Dispose()
$cyanBrush.Dispose()
$yellowBrush.Dispose()
$anatomicalGraphics.Dispose()
$anatomical.Dispose()
$frontImage.Dispose()

# Planche finale 3 × 3.
$canvas = New-Object System.Drawing.Bitmap 3600, 2900
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(25, 27, 31))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$titleFont = New-Font 'Segoe UI' 46 ([System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Font 'Segoe UI' 25
$cellFont = New-Font 'Segoe UI' 29 ([System.Drawing.FontStyle]::Bold)
$measureFont = New-Font 'Consolas' 23
$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(185, 192, 202))
$accentBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(45, 225, 230))
$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(38, 41, 47))

$graphics.DrawString('ACHILLES — CONTRÔLE DES PROPORTIONS — CHECKPOINT 001 v04', $titleFont, $whiteBrush, 40, 24)
$graphics.DrawString('Projection orthographique • échelle constante 2,72 m • pose T symétrique • matériau gris neutre', $subtitleFont, $mutedBrush, 44, 92)

$cells = @(
    @{ File = '001_control_front.png'; Label = 'FACE ORTHOGRAPHIQUE'; Col = 0; Row = 0 },
    @{ File = '001_control_back.png'; Label = 'DOS ORTHOGRAPHIQUE'; Col = 1; Row = 0 },
    @{ File = '001_control_left_profile.png'; Label = 'PROFIL GAUCHE'; Col = 2; Row = 0 },
    @{ File = '001_control_front_three_quarter.png'; Label = 'TROIS-QUARTS AVANT'; Col = 0; Row = 1 },
    @{ File = '001_control_rear_three_quarter.png'; Label = 'TROIS-QUARTS ARRIÈRE'; Col = 1; Row = 1 },
    @{ File = '001_control_anatomical_markers.png'; Label = 'REPÈRES ANATOMIQUES'; Col = 2; Row = 1 },
    @{ File = '001_control_silhouette_front.png'; Label = 'SILHOUETTE — FACE'; Col = 0; Row = 2 },
    @{ File = '001_control_silhouette_left_profile.png'; Label = 'SILHOUETTE — PROFIL'; Col = 1; Row = 2 }
)

foreach ($cell in $cells) {
    $x = 35 + ($cell.Col * 1185)
    $y = 165 + ($cell.Row * 895)
    $graphics.FillRectangle($panelBrush, $x, $y, 1150, 850)
    $graphics.DrawString($cell.Label, $cellFont, $whiteBrush, ($x + 18), ($y + 12))
    $imagePath = Join-Path $previewRoot $cell.File
    $image = [System.Drawing.Image]::FromFile($imagePath)
    try { Draw-FittedImage $graphics $image ($x + 14) ($y + 62) 1122 774 }
    finally { $image.Dispose() }
}

$panelX = 2405
$panelY = 1955
$graphics.FillRectangle($panelBrush, $panelX, $panelY, 1150, 850)
$graphics.DrawString('MESURES PRINCIPALES', $cellFont, $whiteBrush, ($panelX + 18), ($panelY + 12))
$measureLines = @(
    ('Tête                  ' + (Format-Centimeters $measurements.head_height_m)),
    ('Hauteurs de tête      {0:N2}' -f $measurements.head_count),
    ('Deltoïdes             ' + (Format-Centimeters $measurements.maximum_deltoid_width_m)),
    ('Taille                ' + (Format-Centimeters $measurements.waist_width_m)),
    ('Rapport épaules/taille {0:N2}' -f $measurements.shoulder_to_waist_ratio),
    ('Bassin                ' + (Format-Centimeters $measurements.pelvis_width_m)),
    ('Entrejambe            ' + (Format-Centimeters $measurements.crotch_height_m)),
    ('Jambes/buste          {0:N2}' -f $measurements.leg_to_bust_ratio),
    ('Cou L × P             ' + (Format-Centimeters $measurements.neck_width_m) + ' × ' + (Format-Centimeters $measurements.neck_depth_m)),
    ('Tour de cou approx.   ' + (Format-Centimeters $measurements.neck_circumference_approx_m)),
    ('Cuisse L × P          ' + (Format-Centimeters $measurements.thigh_width_m) + ' × ' + (Format-Centimeters $measurements.thigh_depth_m)),
    ('Épaule–poignet        ' + (Format-Centimeters $measurements.shoulder_to_wrist_length_m)),
    ('Poignet au repos Z    ' + (Format-Centimeters $measurements.natural_pose_wrist_height_m)),
    ('Envergure             ' + (Format-Centimeters $measurements.wingspan_m))
)
$lineY = $panelY + 74
foreach ($line in $measureLines) {
    $graphics.DrawString($line, $measureFont, $accentBrush, ($panelX + 24), $lineY)
    $lineY += 50
}

$canvas.Save($boardPath, [System.Drawing.Imaging.ImageFormat]::Png)

$titleFont.Dispose()
$subtitleFont.Dispose()
$cellFont.Dispose()
$measureFont.Dispose()
$whiteBrush.Dispose()
$mutedBrush.Dispose()
$accentBrush.Dispose()
$panelBrush.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output $boardPath
