[CmdletBinding(SupportsShouldProcess=$true)]
param(
    [int]$Port=8766,
    [string]$ApiPython
)
$ErrorActionPreference='Stop'
if($Port -ne 8766){throw 'This launcher only manages the local web app on port 8766.'}
$listeners=@(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if($listeners.Count -eq 0){Write-Host 'IoT Sentinel is already stopped (port 8766 is not listening).';exit 0}
if (-not $ApiPython) {
    $checkoutPython = Join-Path $PSScriptRoot '..\.venv-api\Scripts\python.exe'
    $ApiPython = if (Test-Path -LiteralPath $checkoutPython -PathType Leaf) { $checkoutPython } else { 'D:\ProjectFinal4Y\.venv\Scripts\python.exe' }
}
$expectedApi=(Resolve-Path -LiteralPath $ApiPython -ErrorAction Stop).Path
foreach($serverId in @($listeners | Select-Object -ExpandProperty OwningProcess -Unique)){
    $server=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
    if(-not $server){continue}
    $expectedLaunch='^"?' + [regex]::Escape($expectedApi) + '"?\s'
    $validExecutable=$server.ExecutablePath -eq $expectedApi
    if(-not $validExecutable){
        # A Windows venv launcher can delegate to its base Python executable.
        $launcher=Get-CimInstance Win32_Process -Filter "ProcessId=$($server.ParentProcessId)"
        $validExecutable=$launcher -and $launcher.ExecutablePath -eq $expectedApi -and $launcher.CommandLine -eq $server.CommandLine
    }
    if(-not $validExecutable -or $server.CommandLine -notmatch $expectedLaunch -or $server.CommandLine -notmatch '\buvicorn\s+backend\.app:app\s+--host\s+127\.0\.0\.1\s+--port\s+8766(?:\s|$)'){
        throw 'Port 8766 belongs to an unrecognized process. No process was stopped.'
    }
    $localListeners=@($listeners | Where-Object {$_.OwningProcess -eq $serverId})
    if(@($localListeners | Where-Object {$_.LocalAddress -ne '127.0.0.1'}).Count -gt 0){throw 'Unexpected listener address. No process was stopped.'}
    $current=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
    if(-not $current -or $current.CreationDate -ne $server.CreationDate -or $current.CommandLine -ne $server.CommandLine){throw 'Process identity changed. Try again.'}
    if($PSCmdlet.ShouldProcess("IoT Sentinel API on 127.0.0.1:8766 (PID $serverId)",'Stop local web server')){
        Stop-Process -Id $serverId -Force -ErrorAction Stop
        $null=Wait-Process -Id $serverId -Timeout 10 -ErrorAction SilentlyContinue
        Write-Host 'IoT Sentinel web server stopped. Saved jobs and results are preserved.'
        Write-Host 'A worker already processing a job may finish its current work. Queued jobs resume when the server starts again.'
    }
}
if(-not $WhatIfPreference -and @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue).Count -gt 0){throw 'Port 8766 is still listening. Check the remaining process before trying again.'}
