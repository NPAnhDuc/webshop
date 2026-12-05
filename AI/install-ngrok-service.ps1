param(
    [Parameter(Mandatory=$true)][string]$Hostname,
    [ValidateRange(1,65535)][int]$Port=18019,
    [switch]$CheckOnly,
    [switch]$VerifyRestart,
    [switch]$Uninstall
)
$ErrorActionPreference='Stop'
if ($Hostname -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*\.ngrok-free\.(app|dev)$') {
    throw 'Use the exact assigned ngrok free dev hostname, without scheme or path.'
}
$sourceExe=Join-Path $PSScriptRoot 'runtime/ngrok/ngrok.exe'
$template=Join-Path $PSScriptRoot 'ngrok-config.template.yml'
$installRoot=Join-Path $env:ProgramData 'TechStoreAI/ngrok'
$serviceExe=Join-Path $installRoot 'ngrok.exe'
$configPath=Join-Path $installRoot 'ngrok.yml'
function Invoke-Ngrok([string]$Executable,[string[]]$CommandArgs) {
    # Do not echo native diagnostics: third-party auth errors may contain secrets.
    $previousPreference=$ErrorActionPreference
    try {
        $ErrorActionPreference='Continue'
        $nativeOutput=& $Executable @CommandArgs 2>&1
        $nativeExit=$LASTEXITCODE
    } finally { $ErrorActionPreference=$previousPreference }
    if ($nativeExit -ne 0) { throw "ngrok command failed (exit $nativeExit); diagnostics suppressed to protect credentials." }
}
function Assert-Administrator {
    $principal=New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Open PowerShell with Run as administrator. No elevation is performed automatically.'
    }
}
function Assert-OwnedService {
    $existing=Get-CimInstance Win32_Service -Filter "Name='ngrok'" -ErrorAction SilentlyContinue
    if (-not $existing -or $existing.PathName.IndexOf($serviceExe,[StringComparison]::OrdinalIgnoreCase) -lt 0) {
        throw 'The service is absent or belongs to another installation; no service was changed.'
    }
}
function Test-PublicHealth {
    for ($attempt=0;$attempt -lt 15;$attempt++) {
        try {
            $health=Invoke-RestMethod -Uri "https://$Hostname/health" -Headers @{'ngrok-skip-browser-warning'='1'} -TimeoutSec 5
            if ($health.status -eq 'healthy' -and $health.engineLoaded) { return $true }
        } catch {}
        Start-Sleep -Seconds 2
    }
    return $false
}
if ($Uninstall) {
    Assert-Administrator
    Assert-OwnedService
    Invoke-Ngrok $serviceExe @('service','stop')
    Invoke-Ngrok $serviceExe @('service','uninstall')
    Write-Host 'Only the owned ngrok service was removed; private config retained for manual credential cleanup.'
    return
}
if ($VerifyRestart) {
    Assert-Administrator
    Assert-OwnedService
    if (-not (Test-PublicHealth)) { throw 'Public health failed before restart.' }
    Restart-Service -Name ngrok -ErrorAction Stop
    if (-not (Test-PublicHealth)) { throw 'Public health failed after restart. Cloudflare/Render were not changed.' }
    Write-Host "Public /health passed before and after restart at the same hostname: $Hostname"
    Write-Host 'This is a public URL probe from this PC; a separate external-network probe is still required.'
    return
}
if (-not (Test-Path -LiteralPath $sourceExe -PathType Leaf)) { throw 'Download the official ngrok executable into AI/runtime/ngrok first.' }
$signature=Get-AuthenticodeSignature -LiteralPath $sourceExe
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'ngrok') {
    throw 'The executable does not have the expected valid ngrok publisher signature.'
}
$baseConfig=[IO.File]::ReadAllText($template).Replace('__HOSTNAME__',$Hostname).Replace('__PORT__',[string]$Port)
if ($CheckOnly) {
    $checkPath=Join-Path $PSScriptRoot ('runtime/ngrok/check-'+[guid]::NewGuid().ToString('N')+'.yml')
    try {
        # This credential is deliberately fake and is only used for offline parsing.
        [IO.File]::WriteAllText($checkPath,$baseConfig.Replace('__AUTHTOKEN_JSON__','"offline-check-not-a-secret"'),(New-Object Text.UTF8Encoding($false)))
        Invoke-Ngrok $sourceExe @('config','check','--config',$checkPath)
        Write-Host 'Official agent accepted the generated v3 config. No tunnel or service was started.'
    } finally { if (Test-Path -LiteralPath $checkPath) { Remove-Item -LiteralPath $checkPath } }
    return
}
Assert-Administrator
if (Get-Service -Name ngrok -ErrorAction SilentlyContinue) { throw 'An ngrok service already exists. Refusing to replace it.' }
$health=Invoke-RestMethod -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 5
if ($health.status -ne 'healthy' -or -not $health.engineLoaded) { throw 'The local AI API is not ready; no service was installed.' }
if (Test-Path -LiteralPath $configPath) { throw 'Private ngrok config already exists. Refusing to overwrite credentials.' }
New-Item -ItemType Directory -Path $installRoot -Force | Out-Null
$acl=New-Object Security.AccessControl.DirectorySecurity
$acl.SetAccessRuleProtection($true,$false)
foreach ($sidValue in @('S-1-5-18','S-1-5-32-544')) {
    $sid=New-Object Security.Principal.SecurityIdentifier($sidValue)
    $rule=New-Object Security.AccessControl.FileSystemAccessRule($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow')
    $acl.AddAccessRule($rule)
}
Set-Acl -LiteralPath $installRoot -AclObject $acl
Copy-Item -LiteralPath $sourceExe -Destination $serviceExe -Force
$secret=$null;$pointer=[IntPtr]::Zero
try {
    if ($env:NGROK_AUTHTOKEN) { $secret=$env:NGROK_AUTHTOKEN }
    else {
        $secure=Read-Host 'Paste your ngrok authtoken (hidden; do not use a transcript)' -AsSecureString
        $pointer=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        $secret=[Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    if ($secret -notmatch '^[A-Za-z0-9_-]{15,512}$') { throw 'Unexpected credential format; value not displayed.' }
    $encoded=ConvertTo-Json -InputObject $secret -Compress
    [IO.File]::WriteAllText($configPath,$baseConfig.Replace('__AUTHTOKEN_JSON__',$encoded),(New-Object Text.UTF8Encoding($false)))
} finally {
    if ($pointer -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer) }
    $secret=$null;$encoded=$null;$secure=$null
}
Invoke-Ngrok $serviceExe @('config','check','--config',$configPath)
Invoke-Ngrok $serviceExe @('service','install','--config',$configPath)
Set-Service -Name ngrok -StartupType Automatic
& sc.exe failure ngrok reset= 86400 actions= restart/5000/restart/15000/restart/60000 | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not configure Windows service recovery.' }
& sc.exe failureflag ngrok 1 | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Could not configure failure recovery flag.' }
Invoke-Ngrok $serviceExe @('service','start')
Write-Host 'ngrok service installed with automatic startup and crash recovery.'
Write-Host "Next: verify https://$Hostname/health externally, then use -VerifyRestart. Render and Cloudflare were not changed."
