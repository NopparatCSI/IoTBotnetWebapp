param(
    [string]$ApiPython = 'D:\ProjectFinal4Y\.venv\Scripts\python.exe',
    [string]$RfPython = "$env:USERPROFILE\miniconda3\envs\nongpla\python.exe",
    [int]$Port = 8766
)
# Keep UTF-8 with BOM for Windows PowerShell 5.1 compatibility.
$ErrorActionPreference = 'Stop'
$appDirectory = $PSScriptRoot
if (-not (Test-Path -LiteralPath $ApiPython)) { throw 'ไม่พบ Python ของ API กรุณาระบุ -ApiPython เป็น environment ที่มี FastAPI/uvicorn' }
if (-not (Test-Path -LiteralPath $RfPython)) { throw 'ไม่พบ RF36 Python กรุณาระบุ -RfPython ที่ตรงกับ bundle' }
if (-not (Test-Path -LiteralPath (Join-Path $appDirectory 'frontend\dist\index.html'))) { throw 'ยังไม่มี frontend build กรุณา build ก่อนเปิดเว็บ' }
if ($Port -ne 8766) { throw 'ต้นแบบกำหนด local origin ที่ port 8766 กรุณาใช้ port เดิม' }
$env:SENTINEL_RF_PYTHON = $RfPython
$env:SENTINEL_PORT = [string]$Port
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
Set-Location -LiteralPath $appDirectory
Write-Host 'IoT Sentinel: http://127.0.0.1:8766'
Write-Host ('Stop from another terminal: ' + (Join-Path $appDirectory 'stop-local.cmd'))
Write-Host 'กด Ctrl+C เพื่อหยุด API; งานที่รออยู่เก็บใน local queue และรับต่อเมื่อเปิดบริการใหม่'
& $ApiPython -B -m uvicorn backend.app:app --host 127.0.0.1 --port $Port --no-access-log
