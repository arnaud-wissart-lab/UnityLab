# Compose une comparaison privée entre le visage de construction et les références.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$referenceRoot = Join-Path $projectRoot 'source\references_private'
$previewRoot = Join-Path $projectRoot 'previews'
$outputPath = Join-Path $referenceRoot '002_face_reference_comparison_private.jpg'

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

$pairs = @(
    @{ Reference = 'ref_allocine.jpg'; Model = '002_face_construction_v01_front.png'; Label = 'FACE — TROIE / CONSTRUCTION' },
    @{ Reference = 'ref_pinterest_profile_candidate.jpg'; Model = '002_face_construction_v01_left_three_quarter.png'; Label = 'TROIS-QUARTS — TROIE / CONSTRUCTION' },
    @{ Reference = 'ref_looper.jpg'; Model = '002_face_construction_v01_right_three_quarter.png'; Label = 'DÉTAIL TROIE / CONSTRUCTION OPPOSÉE' },
    @{ Reference = 'ref_side_candidate_01.jpg'; Model = '002_face_construction_v01_left_profile.png'; Label = 'PROFIL SECONDAIRE / CONSTRUCTION — PROFIL STRICT MANQUANT' }
)

$canvas = New-Object System.Drawing.Bitmap 3200, 2500
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(23, 25, 29))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$titleFont = New-Font 'Segoe UI' 42 ([System.Drawing.FontStyle]::Bold)
$labelFont = New-Font 'Segoe UI' 24 ([System.Drawing.FontStyle]::Bold)
$noticeFont = New-Font 'Segoe UI' 22 ([System.Drawing.FontStyle]::Bold)
$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(184, 191, 201))
$noticeBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 205, 80))
$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(38, 41, 47))

$graphics.DrawString('ACHILLES — COMPARAISON PRIVÉE DU VISAGE DE CONSTRUCTION', $titleFont, $whiteBrush, 38, 24)
$graphics.DrawString('Références protégées utilisées uniquement pour le contrôle artistique local', $noticeFont, $noticeBrush, 42, 88)

for ($index = 0; $index -lt $pairs.Count; $index++) {
    $rowY = 145 + ($index * 570)
    $graphics.FillRectangle($panelBrush, 30, $rowY, 3140, 535)
    $graphics.DrawString($pairs[$index].Label, $labelFont, $whiteBrush, 50, ($rowY + 12))

    $referencePath = Join-Path $referenceRoot $pairs[$index].Reference
    $modelPath = Join-Path $previewRoot $pairs[$index].Model
    $reference = [System.Drawing.Image]::FromFile($referencePath)
    $model = [System.Drawing.Image]::FromFile($modelPath)
    try {
        Draw-FittedImage $graphics $reference 45 ($rowY + 58) 1515 455
        Draw-FittedImage $graphics $model 1640 ($rowY + 58) 1515 455
    }
    finally {
        $reference.Dispose()
        $model.Dispose()
    }
}

$graphics.DrawString('RÉFÉRENCE PRIVÉE — NE PAS REDISTRIBUER — RESSEMBLANCE NON DÉFINITIVE', $noticeFont, $noticeBrush, 42, 2446)

$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$parameters = New-Object System.Drawing.Imaging.EncoderParameters 1
$parameters.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 92L
$canvas.Save($outputPath, $codec, $parameters)

$parameters.Dispose()
$titleFont.Dispose()
$labelFont.Dispose()
$noticeFont.Dispose()
$whiteBrush.Dispose()
$mutedBrush.Dispose()
$noticeBrush.Dispose()
$panelBrush.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output $outputPath
