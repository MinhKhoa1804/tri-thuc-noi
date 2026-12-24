# Goi tu office.py. Chi dung ky tu ASCII: PowerShell 5.1 doc sai tep UTF-8 khong co BOM.
param([string]$Source, [string]$Target, [string]$PidFile)
$ErrorActionPreference = 'Stop'
$word = $Source -like '*.docx'
if ($word) { $exe = 'WINWORD'; $class = 'Word.Application' } else { $exe = 'POWERPNT'; $class = 'PowerPoint.Application' }

$before = @(Get-Process $exe -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$app = New-Object -ComObject $class
# Word luon mo tien trinh moi. PowerPoint dung chung tien trinh dang mo cua nguoi dung: khi do khong duoc tat no.
$owned = $word -or $before.Count -eq 0
if ($owned) {
    Get-CimInstance Win32_Process -Filter "Name='$exe.EXE'" |
        Where-Object { $before -notcontains $_.ProcessId -and $_.CommandLine -match 'Automation|Embedding' } |
        Select-Object -First 1 | ForEach-Object { Set-Content -Path $PidFile -Value $_.ProcessId -Encoding ASCII }
}
try {
    $app.AutomationSecurity = 3   # tat macro
    if ($word) {
        $app.Visible = $false
        $app.DisplayAlerts = 0
        $file = $app.Documents.Open($Source, $false, $true, $false)   # chi doc, khong ghi vao danh sach gan day
        $file.ExportAsFixedFormat($Target, 17)
        $file.Close([ref]0)
    } else {
        $app.DisplayAlerts = 1
        $file = $app.Presentations.Open($Source, -1, 0, 0)            # chi doc, khong hien cua so
        # Hien ca slide an, neu khong so trang PDF se lech voi so slide
        foreach ($slide in $file.Slides) { $slide.SlideShowTransition.Hidden = 0 }
        $file.SaveAs($Target, 32)
        $file.Saved = -1
        $file.Close()
    }
} finally {
    if ($owned) { if ($word) { $app.Quit([ref]0) } else { $app.Quit() } }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
