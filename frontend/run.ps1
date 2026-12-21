param([int]$Port = 8501, [string]$Python = '')

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repoRoot
if (-not $Python) {
    $installedPython = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    $Python = if (Test-Path -LiteralPath $installedPython) { $installedPython } else { (Get-Command python).Source }
}

# Start the configured local vendor service only when its endpoint is unavailable.
$localUrl = 'http://127.0.0.1:11434'
$envFile = Join-Path $PSScriptRoot '.env'
if (Test-Path -LiteralPath $envFile) {
    $setting = Get-Content -LiteralPath $envFile | Where-Object { $_ -match '^BRAIN_ROT_LLM_URL=' } | Select-Object -First 1
    if ($setting) { $localUrl = ($setting -split '=', 2)[1].Trim().Trim('"').Trim("'").TrimEnd('/') }
}
$uri = [Uri]$localUrl
if ($uri.Scheme -ne 'http' -or -not $uri.IsLoopback -or $uri.AbsolutePath -ne '/') {
    throw 'BRAIN_ROT_LLM_URL must be a local HTTP loopback endpoint.'
}
try { Invoke-RestMethod -Uri ($localUrl + '/api/tags') -TimeoutSec 3 | Out-Null }
catch {
    $installedOllama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    $ollama = if (Test-Path -LiteralPath $installedOllama) { $installedOllama } else { (Get-Command ollama -ErrorAction SilentlyContinue).Source }
    if ($ollama) {
        $env:OLLAMA_HOST = $uri.Authority
        Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden | Out-Null
        Write-Output 'Started the local Ollama service. The interface reports any remaining connection/model issue.'
    } else { Write-Warning 'Ollama is unavailable; EDA and model inference still work.' }
}

# Avoid terminating any service already using the requested port.
$availablePort = $false
for ($offset = 0; $offset -lt 20; $offset++) {
    $candidatePort = $Port + $offset
    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, $candidatePort)
    try { $listener.Start(); $listener.Stop(); $availablePort = $true; break }
    catch { $listener.Stop() }
}
if (-not $availablePort) { throw 'No available local port in the requested range.' }
$env:PYTHONDONTWRITEBYTECODE = '1'
Write-Output "Brain Rot V2: http://127.0.0.1:$candidatePort"
& $Python -m streamlit run (Join-Path $PSScriptRoot 'app.py') --server.headless=true --server.address=127.0.0.1 --server.port=$candidatePort --browser.gatherUsageStats=false
