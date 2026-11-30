param(
    [string]$SourceImage = ".\bragi-master-logo.png",
    [string]$OutputDir = ".\assets\icons"
)

if (-Not (Test-Path $SourceImage)) {
    Write-Error "Source image not found: $SourceImage"
    exit 1
}

python .\generate_icons.py $SourceImage $OutputDir
