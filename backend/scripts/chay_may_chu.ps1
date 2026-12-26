# Bat may chu cho nguoi khac dung: giao dien va API chung mot dia chi. Nhan Ctrl+C de tat.
# Trong thu muc du an:
#   powershell -ExecutionPolicy Bypass -File backend\scripts\chay_may_chu.ps1              (chi may nay, de xem thu)
#   powershell -ExecutionPolicy Bypass -File backend\scripts\chay_may_chu.ps1 -Internet    (mo ra Internet)
# (Viet khong dau vi Windows PowerShell 5.1 doc sai chu Viet trong tep khong co BOM.)
param([switch]$Internet, [int]$Port = 8000)
$ErrorActionPreference = 'Stop'

$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$backend = Join-Path $root 'backend'
$frontend = Join-Path $root 'frontend'
$python = Join-Path $backend '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) { throw 'Chua cai dat. Hay chay backend\scripts\cai_dat.ps1 truoc.' }
if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
    throw "Cong $port dang duoc dung. Hay tat may chu dang chay (Ctrl+C o cua so do) roi chay lai."
}

$tailscale = $null
if ($Internet) {
    # Khong co khoa co dinh thi moi lan bat lai, moi nguoi deu phai dang nhap lai
    if (-not (Select-String -Path (Join-Path $backend '.env') -Pattern '^JWT_SECRET=.{32,}' -Quiet)) {
        throw 'JWT_SECRET trong backend\.env con trong hoac qua ngan.'
    }
    $found = Get-Command tailscale -ErrorAction SilentlyContinue
    $tailscale = if ($found) { $found.Source } else { "$env:ProgramFiles\Tailscale\tailscale.exe" }
    if (-not (Test-Path $tailscale)) { throw 'Chua cai Tailscale. Xem docs\MAY_CHU.md.' }
    Write-Host 'Kiem tra mat khau mau...' -ForegroundColor Cyan
    & $python (Join-Path $backend 'scripts\mat_khau_mau.py')
    if ($LASTEXITCODE -ne 0) { throw 'Chua mo ra Internet: phai doi mat khau mau truoc. Xem docs\MAY_CHU.md.' }
}

try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 | Out-Null }
catch { Write-Warning 'Ollama chua chay: thu vien va tim kiem van dung duoc, tro ly thi khong. Hay mo ung dung Ollama.' }

Write-Host 'Dong goi giao dien...' -ForegroundColor Cyan
Push-Location $frontend
try {
    npm run build:real
    if ($LASTEXITCODE -ne 0) { throw 'Dong goi giao dien khong thanh cong.' }
} finally { Pop-Location }

$env:FRONTEND_DIR = Join-Path $frontend 'dist'
Push-Location $backend
try {
    if ($Internet) {
        # Lan dau, lenh nay hien mot duong link de bat Funnel cho tai khoan Tailscale
        & $tailscale funnel --bg $port
        if ($LASTEXITCODE -ne 0) { throw 'Khong mo duoc duong link Tailscale.' }
    }
    Write-Host "Tren may nay: http://localhost:$port    Nhan Ctrl+C de tat." -ForegroundColor Green
    # Chi nghe tren chinh may nay; nguoi ngoai di qua Tailscale nen khong can mo tuong lua
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port $port
} finally {
    if ($Internet) { & $tailscale funnel --https=443 off }
    Pop-Location
    Remove-Item Env:FRONTEND_DIR -ErrorAction SilentlyContinue
}
