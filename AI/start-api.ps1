param(
    [int]$Port = 8000,
    [int]$OllamaPort = 11435,
    [int]$EmbeddingPort = 8011,
    [string]$Model = 'qwen3:4b-instruct-2507-q4_K_M',
    [string]$Database = 'data/business_sql/scenario_v1/shop.sqlite',
    [switch]$Sparse,
    [switch]$AdminAgent,   # kept for old commands; the agent is the default now
    [switch]$LegacyAdmin,  # admin chat on the old engine instead of the agent
    [string]$AdminModel = '',
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$apiRoot = $PSScriptRoot
$pythonPath = Join-Path $apiRoot '.venv/Scripts/python.exe'
$ollamaPath = Join-Path $apiRoot 'runtime/ollama/ollama.exe'
$embeddingPython = Join-Path $apiRoot '.venv-kev/Scripts/python.exe'
$databasePath = if ([IO.Path]::IsPathRooted($Database)) { $Database } else { Join-Path $apiRoot $Database }
foreach ($required in @($pythonPath, $ollamaPath, $databasePath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) { throw "Missing runtime file: $required" }
}
if (-not $Sparse -and -not (Test-Path -LiteralPath $embeddingPython -PathType Leaf)) {
    throw 'Vietnamese embedding runtime missing. Install it or use -Sparse.'
}
if ($Port -lt 1 -or $Port -gt 65535 -or $OllamaPort -lt 1 -or $OllamaPort -gt 65535 -or $EmbeddingPort -lt 1 -or $EmbeddingPort -gt 65535) { throw 'Ports must be between 1 and 65535.' }
if (@($Port, $OllamaPort, $EmbeddingPort | Select-Object -Unique).Count -ne 3) { throw 'API, Ollama and embedding ports must differ.' }
Write-Host "Model: $Model; pipeline: basic_rag/grounded; hybrid: $(-not $Sparse)"
Write-Host "Database: $databasePath"
if ($CheckOnly) { return }

# Use explicit process configuration; never implicitly load a private .env.
$env:PYTHON_DOTENV_DISABLED = '1'
$env:CHATBOT_MODE = 'basic_rag'
$env:RAG_PIPELINE = 'grounded'
$env:LLM_PROVIDER = 'ollama'
$env:OLLAMA_HOST = "127.0.0.1:$OllamaPort"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:$OllamaPort"
$env:OLLAMA_MODELS = Join-Path $apiRoot 'models/ollama'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_VULKAN = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:LLAMA_ARG_CACHE_RAM = '0'
$env:OLLAMA_MODEL = $Model
$env:OLLAMA_ROUTER_MODEL = $Model
$env:OLLAMA_SELECTOR_MODEL = $Model
$env:OLLAMA_NUM_GPU = '99'
$env:SHOP_DATABASE = (Resolve-Path -LiteralPath $databasePath).Path
$env:RAG_ANSWER_MODE = 'extractive'
$env:RAG_RERANK = '0'
$env:RAG_SYNTHESIS = '0'
$runtimeDirectory = Join-Path $apiRoot 'runtime/api-local'
New-Item -ItemType Directory -Path $runtimeDirectory -Force | Out-Null
try { Invoke-RestMethod "$($env:OLLAMA_BASE_URL)/api/tags" -TimeoutSec 2 | Out-Null }
catch {
    Start-Process -FilePath $ollamaPath -ArgumentList 'serve' -WorkingDirectory $apiRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDirectory 'ollama.out.log') -RedirectStandardError (Join-Path $runtimeDirectory 'ollama.err.log') | Out-Null
}
$modelFound = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $installed = Invoke-RestMethod "$($env:OLLAMA_BASE_URL)/api/tags" -TimeoutSec 2
        if ($installed.models.name -notcontains $Model) { throw "Model '$Model' is not installed in the running Ollama service." }
        $modelFound = $true
        break
    } catch { Start-Sleep -Seconds 1 }
}
if (-not $modelFound) { throw "Ollama or model '$Model' is unavailable. No model was downloaded." }
if ($Sparse) {
    $env:VI_EMBEDDING_URL = ''
    $env:RAG_EVIDENCE_RERANK = '0'
} else {
    $env:VI_EMBEDDING_URL = "http://127.0.0.1:$EmbeddingPort"
    $env:VI_EMBEDDING_PORT = "$EmbeddingPort"
    $env:VI_UNDERSTANDING_ADAPTER = '0'
    $env:HF_HUB_OFFLINE = '1'
    $env:RAG_EVIDENCE_RERANK = '1'
    try { Invoke-RestMethod "$($env:VI_EMBEDDING_URL)/health" -TimeoutSec 2 | Out-Null }
    catch {
        Start-Process -FilePath $embeddingPython -ArgumentList 'scripts/vietnamese_embedding_service.py' -WorkingDirectory $apiRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $runtimeDirectory 'embedding.out.log') -RedirectStandardError (Join-Path $runtimeDirectory 'embedding.err.log') | Out-Null
    }
    $embeddingReady = $false
    for ($attempt = 0; $attempt -lt 300; $attempt++) {
        try {
            $embedding = Invoke-RestMethod "$($env:VI_EMBEDDING_URL)/health" -TimeoutSec 2
            if ($embedding.ready -and $embedding.evidence_reranker) { $embeddingReady = $true; break }
        } catch {}
        Start-Sleep -Seconds 1
    }
    if (-not $embeddingReady) { throw 'Embedding/reranker is not ready. Inspect runtime/api-local logs or use -Sparse.' }
}
# Admin chat: LangGraph analytics agent by default (falls back to the engine if the agent fails).
# Default since 2026-12-04, after admin held-out round 3 (55/60; every carried case passed).
# -LegacyAdmin switches back to the old engine.
if ($AdminAgent -and $LegacyAdmin) { throw 'Choose either -AdminAgent or -LegacyAdmin.' }
if (-not $LegacyAdmin) {
    $env:ADMIN_ENGINE = 'agent'
    $env:ADMIN_AGENT_MODEL = if ($AdminModel) { $AdminModel } else { $Model }
    Write-Host "Admin chat: analytics agent, model $($env:ADMIN_AGENT_MODEL)"
} else {
    $env:ADMIN_ENGINE = ''
    Write-Host 'Admin chat: legacy engine (-LegacyAdmin)'
}
if (-not $env:AI_INTERNAL_KEY) { Write-Host 'Admin API is locked until AI_INTERNAL_KEY is provided in the process environment.' }
Write-Host "Local API: http://127.0.0.1:$Port (Ctrl+C to stop API)"
Push-Location $apiRoot
try { & $pythonPath -m uvicorn api_server:app --host 127.0.0.1 --port $Port }
finally { Pop-Location }
