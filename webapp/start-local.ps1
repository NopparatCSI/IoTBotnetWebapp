param(
    [string]$ApiPython,
    [string]$RfPython = "$env:USERPROFILE\miniconda3\envs\nongpla\python.exe",
    [int]$Port = 8766,
    [switch]$DisablePhase1
)
# Keep UTF-8 with BOM for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = 'Stop'
$appDirectory = $PSScriptRoot
if (-not $ApiPython) {
    $checkoutPython = Join-Path $PSScriptRoot '..\.venv-api\Scripts\python.exe'
    $ApiPython = if (Test-Path -LiteralPath $checkoutPython -PathType Leaf) { $checkoutPython } else { 'D:\ProjectFinal4Y\.venv\Scripts\python.exe' }
}
if (-not (Test-Path -LiteralPath $ApiPython -PathType Leaf)) { throw 'ไม่พบ Python ของ API กรุณาระบุ -ApiPython เป็น environment ที่มี FastAPI/uvicorn' }
if (-not (Test-Path -LiteralPath $RfPython -PathType Leaf)) { throw 'ไม่พบ RF36 Python กรุณาระบุ -RfPython ที่ตรงกับ bundle' }
if (-not (Test-Path -LiteralPath (Join-Path $appDirectory 'frontend\dist\index.html'))) { throw 'ยังไม่มี frontend build กรุณา build ก่อนเปิดเว็บ' }
if ($Port -ne 8766) { throw 'ต้นแบบกำหนด local origin ที่ port 8766 กรุณาใช้ port เดิม' }
$ApiPython = (Resolve-Path -LiteralPath $ApiPython).Path
$RfPython = (Resolve-Path -LiteralPath $RfPython).Path
if (-not $DisablePhase1) {
    $pdfDependencies = Join-Path $appDirectory '.localdata\phase1-pdf'
    if (Test-Path -LiteralPath $pdfDependencies -PathType Container) {
        $env:PYTHONPATH = if ($env:PYTHONPATH) { "$pdfDependencies;$env:PYTHONPATH" } else { $pdfDependencies }
    }
    & $ApiPython -B -c 'import fpdf, uharfbuzz; fpdf.FPDF.set_text_shaping'
    if ($LASTEXITCODE -ne 0) { throw 'Phase 1 PDF dependencies are unavailable. Use the existing PDF environment or start with -DisablePhase1.' }
}
$phase1 = if ($DisablePhase1) { '0' } else { '1' }
$env:SENTINEL_PHASE1_NOTIFICATIONS = $phase1
$env:SENTINEL_PHASE1_CASES = $phase1
$env:SENTINEL_PHASE1_REPORTS = $phase1
if ([string]::IsNullOrWhiteSpace($env:SENTINEL_CONSOLE_DATA)) {
    $env:SENTINEL_CONSOLE_DATA = Join-Path $appDirectory '.localdata\it-console'
}
if ([string]::IsNullOrWhiteSpace($env:SENTINEL_DATA_DIR)) {
    $env:SENTINEL_DATA_DIR = Join-Path $appDirectory '.localdata'
}
$env:SENTINEL_RF_PYTHON = $RfPython
$env:SENTINEL_PORT = [string]$Port
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
Set-Location -LiteralPath $appDirectory
Write-Host 'IoT Sentinel: http://127.0.0.1:8766'
Write-Host ('Stop from another terminal: ' + (Join-Path $appDirectory 'stop-local.cmd'))
Write-Host 'กด Ctrl+C เพื่อหยุด API; งานที่รออยู่เก็บใน local queue และรับต่อเมื่อเปิดบริการใหม่'
& $ApiPython -B -m uvicorn backend.app:app --host 127.0.0.1 --port $Port --no-access-log
exit $LASTEXITCODE
