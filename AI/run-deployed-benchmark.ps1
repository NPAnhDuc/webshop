# Đo trợ lý admin trên bản đã deploy: người dùng -> backend Render -> ngrok -> API AI trên máy -> Ollama.
# Chạy trong thư mục AI/, SAU KHI đã bật AI cho Render bằng .\start-production-ai.ps1 (script đó tự báo AI online).
# Token owner chỉ được nhập lúc chạy (ẩn ký tự), giữ trong biến môi trường của tiến trình này, xóa khi xong.
# Script không đọc .env, không ghi token ra file.
param(
    [string]$Backend = 'https://webshop-cwnn.onrender.com',
    [string]$Out = "..\outputs\admin-e2e-deployed-$(Get-Date -Format yyyyMMdd)",
    [int]$TimeoutSeconds = 150
)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$runner = Join-Path $PSScriptRoot 'evaluation\admin_e2e_v1\run_e2e.py'
$env:PYTHONIOENCODING = 'utf-8'

Write-Host "1/4 Kiểm tra backend Render nối được AI..."
$status = Invoke-RestMethod -Uri "$Backend/api/ai/status" -TimeoutSec 90
if (-not $status.online) {
    Write-Host "AI chưa online qua Render: $($status.message)" -ForegroundColor Yellow
    Write-Host 'Chạy .\start-production-ai.ps1 (bật ngrok, API AI và cập nhật Render), rồi chạy lại script này.'
    exit 1
}
Write-Host 'AI online qua Render.' -ForegroundColor Green

Write-Host '2/4 Dán token owner (đăng nhập trang admin đã deploy, F12 > Console: localStorage.getItem("techstore_admin_token"), bỏ dấu ngoặc kép).'
$secure = Read-Host -Prompt 'Token owner (không hiện ký tự)' -AsSecureString
$env:ADMIN_OWNER_BEARER_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
try {
    $headers = @{ Authorization = "Bearer $($env:ADMIN_OWNER_BEARER_TOKEN)" }
    Write-Host '3/4 Dashboard khai phá qua Render (lần đầu có thể mất 20-60 giây)...'
    $insights = Invoke-RestMethod -Uri "$Backend/admin/dashboard/insights" -Headers $headers -TimeoutSec 180
    if ($insights.success) {
        $d = $insights.data
        $first = $d.trend.rows | Select-Object -First 1
        Write-Host ("   status={0}, tháng={1}, K={2}, luật mua kèm={3}, doanh thu {4}={5}" -f $d.status, $d.trend.rows.Count, $d.segments.selected_k, $d.basket_rules.rules.Count, $first.month, $first.revenue)
    } else {
        Write-Host "   Không lấy được dữ liệu: $($insights.reason)" -ForegroundColor Yellow
    }

    Write-Host "4/4 Chạy bộ admin_e2e_v1 qua Render (khoảng 15-25 phút)..."
    & $python $runner --target backend --base-url $Backend --timeout $TimeoutSeconds --out $Out
    Write-Host "Xong. Kết quả: $Out\report.md và $Out\backend-results.json" -ForegroundColor Green
}
finally {
    Remove-Item Env:ADMIN_OWNER_BEARER_TOKEN -ErrorAction SilentlyContinue
    $secure.Dispose()
}
