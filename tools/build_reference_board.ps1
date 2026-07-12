# Construit une planche privée sans dépendance externe.
Add-Type -AssemblyName System.Drawing

$projectRoot = Split-Path -Parent $PSScriptRoot
$referenceRoot = Join-Path $projectRoot 'source\references_private'
$outputPath = Join-Path $referenceRoot 'reference_board_private.jpg'

$items = @(
    @{ File = 'ref_allocine.jpg'; Label = 'FACE — TROIE' },
    @{ File = 'ref_pinterest_profile_candidate.jpg'; Label = 'TROIS-QUARTS — TROIE' },
    @{ File = 'ref_side_candidate_01.jpg'; Label = 'PROFIL — RÉFÉRENCE ANATOMIQUE SECONDAIRE' },
    @{ File = 'ref_looper.jpg'; Label = 'DÉTAILS DU VISAGE — TROIE' }
)

$canvas = New-Object System.Drawing.Bitmap 2400, 1600
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.Clear([System.Drawing.Color]::FromArgb(28, 30, 34))
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

$labelFont = New-Object System.Drawing.Font 'Segoe UI', 28, ([System.Drawing.FontStyle]::Bold)
$noticeFont = New-Object System.Drawing.Font 'Segoe UI', 24, ([System.Drawing.FontStyle]::Bold)
$whiteBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$noticeBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 213, 92))

for ($index = 0; $index -lt $items.Count; $index++) {
    $column = $index % 2
    $row = [math]::Floor($index / 2)
    $cellX = 40 + ($column * 1180)
    $cellY = 45 + ($row * 735)
    $cellWidth = 1140
    $cellHeight = 660

    $sourcePath = Join-Path $referenceRoot $items[$index].File
    $image = [System.Drawing.Image]::FromFile($sourcePath)
    try {
        $scale = [math]::Min($cellWidth / $image.Width, $cellHeight / $image.Height)
        $width = [int]($image.Width * $scale)
        $height = [int]($image.Height * $scale)
        $x = $cellX + [int](($cellWidth - $width) / 2)
        $y = $cellY + [int](($cellHeight - $height) / 2)
        $graphics.DrawImage($image, $x, $y, $width, $height)
        $graphics.DrawString($items[$index].Label, $labelFont, $whiteBrush, $cellX, ($cellY + $cellHeight + 8))
    }
    finally {
        $image.Dispose()
    }
}

$graphics.DrawString('RÉFÉRENCE PRIVÉE — NE PAS REDISTRIBUER', $noticeFont, $noticeBrush, 40, 1545)

$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$parameters = New-Object System.Drawing.Imaging.EncoderParameters 1
$parameters.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 92L
$canvas.Save($outputPath, $codec, $parameters)

$parameters.Dispose()
$whiteBrush.Dispose()
$noticeBrush.Dispose()
$labelFont.Dispose()
$noticeFont.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output $outputPath
