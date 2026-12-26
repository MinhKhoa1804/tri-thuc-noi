# Cai toan bo moi truong chay Tri Thuc Noi tren mot may Windows moi. Chay lai duoc, buoc nao xong roi thi bo qua.
# Cach dung, trong thu muc du an:  powershell -ExecutionPolicy Bypass -File backend\scripts\cai_dat.ps1
# (Viet khong dau vi Windows PowerShell 5.1 doc sai chu Viet trong tep khong co BOM.)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$venvPython = Join-Path $backend '.venv\Scripts\python.exe'
$model = 'qwen2.5:3b'

function Write-Step($text) { Write-Host "`n=== $text" -ForegroundColor Cyan }

function Assert-Success($what) {
    if ($LASTEXITCODE -ne 0) { throw "$what khong thanh cong (ma $LASTEXITCODE)" }
}

function Update-Path {
    # Phan mem vua cai chi them vao PATH cua cua so mo sau, nen phai doc lai
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Install-Tool($id) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw 'May chua co winget. Hay cap nhat "App Installer" trong Microsoft Store roi chay lai.'
    }
    winget install --id $id -e --silent --accept-source-agreements --accept-package-agreements | Out-Host
    Assert-Success "Cai $id"
    Update-Path
}

function Find-Python {
    # Dung dung 3.12: underthesea chua co ban cai san cho Python qua moi
    $places = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:ProgramFiles\Python312\python.exe",
        "$env:LOCALAPPDATA\Python\pythoncore-3.12-64\python.exe"
    )
    $places | Where-Object { Test-Path $_ } | Select-Object -First 1
}

function Test-Ollama {
    try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 | Out-Null; $true } catch { $false }
}

Write-Step "Kiem tra may (du an o $root)"
$drive = Get-PSDrive -Name $root.Substring(0, 1)
if ($drive.Free -lt 8GB -and -not (Test-Path $venvPython)) { throw "O $($drive.Name): con duoi 8 GB trong, khong du cho." }
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
Write-Host "RAM $ram GB, o $($drive.Name): con $([math]::Round($drive.Free / 1GB)) GB trong"
if ($ram -lt 8) { Write-Warning 'RAM duoi 8 GB: tro ly se rat cham hoac khong chay duoc.' }

Write-Step 'Git, Node.js'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Install-Tool 'Git.Git' }
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node -or [int]((node --version) -replace '^v(\d+).*', '$1') -lt 22) { Install-Tool 'OpenJS.NodeJS.LTS' }
Write-Host "$(git --version), Node $(node --version)"

Write-Step 'Python 3.12 va thu vien (lau nhat, khoang 1 GB)'
if (-not (Test-Path $venvPython)) {
    $python = Find-Python
    if (-not $python) { Install-Tool 'Python.Python.3.12'; $python = Find-Python }
    if (-not $python) { throw 'Da cai Python 3.12 nhung khong tim thay python.exe. Hay mo cua so moi va chay lai.' }
    & $python -m venv (Join-Path $backend '.venv')
    Assert-Success 'Tao moi truong Python'
}
& $venvPython -m pip install --disable-pip-version-check -q -r (Join-Path $backend 'requirements.lock.txt')
Assert-Success 'Cai thu vien Python'

Write-Step 'Tep cau hinh .env'
$envFile = Join-Path $backend '.env'
if (-not (Test-Path $envFile)) {
    # Khoa JWT sinh rieng cho may nay, khong chep tu may cu
    $code = "import pathlib,secrets,sys; s=pathlib.Path(sys.argv[1]).read_text('utf-8'); pathlib.Path(sys.argv[2]).write_text(s.replace('JWT_SECRET=','JWT_SECRET='+secrets.token_hex(32),1),'utf-8')"
    & $venvPython -c $code (Join-Path $root '.env.example') $envFile
    Assert-Success 'Tao .env'
}

Write-Step 'OCR tieng Viet'
& (Join-Path $PSScriptRoot 'setup_ocr.ps1')

Write-Step 'Mo hinh nhung (khoang 490 MB)'
if (-not (Test-Path (Join-Path $backend 'data\models\multilingual-e5-small\model.safetensors'))) {
    & $venvPython (Join-Path $PSScriptRoot 'setup_embedding.py')
    Assert-Success 'Tai mo hinh nhung'
}

Write-Step "Ollama va mo hinh $model (khoang 1,9 GB)"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { Install-Tool 'Ollama.Ollama' }
if (-not (Test-Ollama)) {
    Start-Process ollama -ArgumentList 'serve' -WindowStyle Hidden
    for ($i = 0; $i -lt 30 -and -not (Test-Ollama); $i++) { Start-Sleep 1 }
    if (-not (Test-Ollama)) { throw 'Ollama chua chay. Hay mo Ollama tu menu Start roi chay lai.' }
}
ollama pull $model
Assert-Success "Tai $model"

Write-Step 'Giao dien'
Push-Location $frontend
# npm.cmd chu khong phai npm: may moi thuong chan chay npm.ps1
try { npm.cmd ci --no-fund --no-audit; Assert-Success 'Cai thu vien giao dien' } finally { Pop-Location }

Write-Step 'Du lieu'
if (Test-Path (Join-Path $backend 'data\app.db')) {
    Write-Host 'Da co du lieu, giu nguyen.'
} else {
    $backup = Get-ChildItem (Join-Path $backend 'data\backups') -Filter 'sao-luu-*.zip' -ErrorAction SilentlyContinue |
        Sort-Object Name | Select-Object -Last 1
    if ($backup) {
        & $venvPython (Join-Path $PSScriptRoot 'restore.py') --yes $backup.FullName
        Assert-Success 'Phuc hoi du lieu'
    } else {
        & $venvPython (Join-Path $PSScriptRoot 'seed.py')
        Assert-Success 'Tao du lieu mau'
    }
}

if (-not (Test-Path "$env:ProgramFiles\Microsoft Office\root\Office16\WINWORD.EXE")) {
    Write-Warning 'Khong thay Microsoft Office: tep Word, PowerPoint tai len moi chi hien chu, khong hien trang goc. PDF van binh thuong.'
}

Write-Host "`nXONG. Mo hai cua so PowerShell, moi cua so chay mot lenh:" -ForegroundColor Green
Write-Host "  cd '$backend'; .venv\Scripts\python.exe -m uvicorn app.main:app --reload"
Write-Host "  cd '$frontend'; npm.cmd run dev"
Write-Host 'Roi mo http://localhost:5173'
