param([int]$PollSeconds=60)
$ErrorActionPreference='Stop'
if (-not $env:RENDER_API_KEY) { throw 'Provide RENDER_API_KEY in this process environment; no credential file is read.' }
$demoPython=Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$demoScript=Join-Path $PSScriptRoot 'scripts/demo_supervisor.py'
if (-not (Test-Path -LiteralPath $demoPython)) { throw 'Python runtime is missing.' }
if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'start-api.ps1'))) { throw 'start-api.ps1 is missing.' }
$demoLogs=Join-Path $PSScriptRoot 'runtime/demo-supervisor'
New-Item -ItemType Directory -Path $demoLogs -Force | Out-Null
$env:PYTHONIOENCODING='utf-8'
$demoProcess=Start-Process -FilePath $demoPython -ArgumentList @($demoScript,'--root',$PSScriptRoot,'--poll',"$PollSeconds") -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $demoLogs 'supervisor.out.log') -RedirectStandardError (Join-Path $demoLogs 'supervisor.err.log')
Remove-Item Env:RENDER_API_KEY
Write-Host "Demo supervisor PID $($demoProcess.Id). State: $demoLogs/state.json"
