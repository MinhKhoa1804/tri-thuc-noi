# Cai Tesseract OCR va goi tieng Viet (chay mot lan tren may moi).
# Cach dung, trong thu muc backend:  powershell -ExecutionPolicy Bypass -File scripts\setup_ocr.ps1
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

if (-not (Test-Path 'C:\Program Files\Tesseract-OCR\tesseract.exe') -and -not (Get-Command tesseract -ErrorAction SilentlyContinue)) {
    winget install --id UB-Mannheim.TesseractOCR -e --silent --accept-source-agreements --accept-package-agreements
    if ($LASTEXITCODE -ne 0) { throw "winget khong cai duoc Tesseract (ma $LASTEXITCODE)" }
}

$dir = Join-Path $PSScriptRoot '..\data\tessdata'
$file = Join-Path $dir 'vie.traineddata'
if (-not (Test-Path $file)) {
    New-Item -ItemType Directory -Force $dir | Out-Null
    $temp = "$file.tmp"
    Invoke-WebRequest 'https://github.com/tesseract-ocr/tessdata_best/raw/main/vie.traineddata' -OutFile $temp -UseBasicParsing
    Move-Item $temp $file
}
Write-Host 'OCR tieng Viet da san sang.'
