# Bật AI cho bản web trên Render: ngrok -> API AI trên máy (cổng $Port) -> Ollama.
# Mỗi lần chạy tạo một AI_INTERNAL_KEY mới và cập nhật Render (AI_SERVICE_URL, AI_INTERNAL_KEY), rồi deploy lại backend.
# Bí mật chỉ nằm trong biến môi trường của tiến trình: NGROK_AUTHTOKEN và RENDER_API_KEY lấy từ môi trường
# (thiếu thì hỏi, nhập ẩn); khóa nội bộ chỉ có trong tiến trình API và trên Render. Không ghi bí mật ra file.
# Chạy lại script này sau khi khởi động lại máy. Tắt: dừng các tiến trình ngrok.exe, ollama.exe, python (uvicorn) của AI.
param(
    [string]$RenderServiceId = 'srv-dbc3eim1egvs739c89h0',
    [string]$Backend = 'https://webshop-cwnn.onrender.com',
    [int]$Port = 18019,
    [switch]$Dense
)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$logs = Join-Path $root 'runtime/production'
New-Item -ItemType Directory -Path $logs -Force | Out-Null

function Read-Secret([string]$Name, [string]$Prompt) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if (-not $value) {
        $secure = Read-Host -Prompt $Prompt -AsSecureString
        $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        try { $value = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr); $secure.Dispose() }
    }
    if (-not $value) { throw "$Name trống." }
    return $value
}

$renderKey = Read-Secret 'RENDER_API_KEY' 'Render API key (ẩn)'
$ngrokToken = Read-Secret 'NGROK_AUTHTOKEN' 'ngrok authtoken (ẩn)'
Remove-Item Env:RENDER_API_KEY, Env:NGROK_AUTHTOKEN -ErrorAction SilentlyContinue
$renderHeaders = @{ Authorization = "Bearer $renderKey"; Accept = 'application/json' }

foreach ($p in @($Port, 4047)) {
    if (Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue) { throw "Cổng $p đang bận; tắt phiên AI/ngrok cũ trước." }
}

# 1. ngrok: config file has no secret; the token reaches the child through its environment only.
$ngrokConfig = Join-Path $logs 'ngrok.yml'
Set-Content -LiteralPath $ngrokConfig -Encoding ascii -Value "version: `"3`"`nagent:`n  web_addr: 127.0.0.1:4047`n"
# --inspect=false: the local inspector would otherwise keep every request, including the internal-key header.
$env:NGROK_AUTHTOKEN = $ngrokToken
try {
    Start-Process -FilePath (Join-Path $root 'runtime/ngrok/ngrok.exe') -WindowStyle Hidden `
        -ArgumentList @('http', "$Port", '--inspect=false', '--config', $ngrokConfig, '--log', (Join-Path $logs 'ngrok.log'), '--log-format', 'logfmt') | Out-Null
} finally {
    Remove-Item Env:NGROK_AUTHTOKEN -ErrorAction SilentlyContinue
    $ngrokToken = $null
}
$publicUrl = $null
for ($i = 0; $i -lt 30 -and -not $publicUrl; $i++) {
    Start-Sleep -Seconds 1
    try { $publicUrl = ((Invoke-RestMethod 'http://127.0.0.1:4047/api/tunnels' -TimeoutSec 2).tunnels | Where-Object { $_.public_url -like 'https://*' } | Select-Object -First 1).public_url } catch {}
}
if (-not $publicUrl) { throw 'ngrok chưa mở được tunnel; xem runtime/production/ngrok.log.' }
Write-Host "1/4 ngrok: $publicUrl"

# 2. AI API with a fresh internal key, detached so it outlives this window.
$bytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$internalKey = -join ($bytes | ForEach-Object { $_.ToString('x2') })
$apiArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $root 'start-api.ps1'), '-Port', "$Port")
if (-not $Dense) { $apiArgs += '-Sparse' }
$env:AI_INTERNAL_KEY = $internalKey
$env:SHOP_WEB_STOCK = '1'  # customers' stock answers follow the storefront inventory they see
try {
    Start-Process -FilePath 'powershell.exe' -ArgumentList $apiArgs -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs 'api.out.log') -RedirectStandardError (Join-Path $logs 'api.err.log') | Out-Null
} finally {
    Remove-Item Env:AI_INTERNAL_KEY -ErrorAction SilentlyContinue
}
$healthy = $false
for ($i = 0; $i -lt 180 -and -not $healthy; $i++) {
    Start-Sleep -Seconds 2
    try { Invoke-RestMethod "http://127.0.0.1:$Port/health" -TimeoutSec 3 | Out-Null; $healthy = $true } catch {}
}
if (-not $healthy) { throw 'API AI chưa lên; xem runtime/production/api.*.log.' }
Write-Host "2/4 API AI: http://127.0.0.1:$Port ($(if ($Dense) { 'hybrid' } else { 'sparse' }))"

# 3. Render: point the backend at the tunnel with the new key, then redeploy so the values take effect.
$base = "https://api.render.com/v1/services/$RenderServiceId"
foreach ($pair in @(@('AI_SERVICE_URL', $publicUrl), @('AI_INTERNAL_KEY', $internalKey))) {
    Invoke-RestMethod -Method Put -Uri "$base/env-vars/$($pair[0])" -Headers $renderHeaders -ContentType 'application/json' `
        -Body (@{ value = $pair[1] } | ConvertTo-Json) | Out-Null
}
$internalKey = $null
$deploy = Invoke-RestMethod -Method Post -Uri "$base/deploys" -Headers $renderHeaders -ContentType 'application/json' -Body '{}'
Write-Host "3/4 Render: đã cập nhật biến môi trường, deploy $($deploy.id) đang chạy..."
$status = ''
for ($i = 0; $i -lt 90 -and $status -notin @('live', 'build_failed', 'update_failed', 'canceled', 'deactivated'); $i++) {
    Start-Sleep -Seconds 10
    $status = (Invoke-RestMethod -Uri "$base/deploys/$($deploy.id)" -Headers $renderHeaders).status
}
$renderHeaders = $null; $renderKey = $null
if ($status -ne 'live') {
    # The new URL/key are already stored on Render; the next successful deploy (or a rerun of this script) applies them.
    throw "Deploy Render kết thúc với trạng thái: $status. Biến môi trường đã đổi; chạy lại script này."
}

# 4. End to end: Render backend -> ngrok -> this machine.
$ai = Invoke-RestMethod -Uri "$Backend/api/ai/status" -TimeoutSec 90
if (-not $ai.online) { throw "Render chưa thấy AI ($($ai.message)); xem runtime/production/*.log." }
Write-Host '4/4 Render thấy AI: online=True' -ForegroundColor Green
