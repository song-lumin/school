# One-key switch for the AI confidenice channel.
# Usage:
#   .\demo-data\switch-ai.ps1              # default profile: 3b
#   .\demo-data\switch-ai.ps1 -Profile 7b
#   .\demo-data\switch-ai.ps1 -Profile 3b-double
#   .\demo-data\switch-ai.ps1 -Profile rule   # disable model, rule engine only
param(
  [ValidateSet('3b', '7b', '3b-double', '7b-double', 'rule')]
  [string]$Profile = '3b',
  [switch]$SkipWarmUp
)
$ErrorActionPreference = 'Stop'
$root = 'D:\codex\codex-data\schoollose'
$compose = Join-Path $root 'docker\docker-compose.yml'

switch ($Profile) {
  '3b'        { $model = 'qwen2.5:3b-instruct'; $double = 'false'; $timeout = '25000'; $enabled = 'true' }
  '7b'        { $model = 'qwen2.5:7b-instruct'; $double = 'false'; $timeout = '45000'; $enabled = 'true' }
  '3b-double' { $model = 'qwen2.5:3b-instruct'; $double = 'true';  $timeout = '45000'; $enabled = 'true' }
  '7b-double' { $model = 'qwen2.5:7b-instruct'; $double = 'true';  $timeout = '60000'; $enabled = 'true' }
  'rule'      { $model = 'qwen2.5:3b-instruct'; $double = 'false'; $timeout = '25000'; $enabled = 'false' }
}

$env:AI_CONFIDENCE_ENABLED    = $enabled
$env:AI_CONFIDENCE_PROVIDER   = 'ollama'
$env:OLLAMA_BASE_URL          = 'http://host.docker.internal:11434'
$env:OLLAMA_MODEL             = $model
$env:AI_CONFIDENCE_TIMEOUT_MS = $timeout
$env:AI_CONFIDENCE_DOUBLE_CHECK = $double

Write-Host "== profile: $Profile  model=$model  double=$double  timeout=$timeout ms  enabled=$enabled"

# Free the other model first: 3b + 7b resident at once pushes this 16GB box into swap
# and the first judgement balloons to 30s+.
try {
  $ps = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/ps' -TimeoutSec 5
  foreach ($m in $ps.models) {
    if ($m.name -ne $model) {
      $unload = @{ model = $m.name; keep_alive = 0 } | ConvertTo-Json
      Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/generate' -Method Post -ContentType 'application/json' -Body $unload -TimeoutSec 30 | Out-Null
      Write-Host "   unloaded $($m.name) to free memory"
    }
  }
} catch { Write-Host '   (cannot query ollama ps, skip unload)' }

# Warm the model first so the demo does not pay a cold start (13-29s) on stage.
if ($enabled -eq 'true' -and -not $SkipWarmUp) {
  $body = @{ model = $model; messages = @(@{ role = 'user'; content = 'hi' }); stream = $false; keep_alive = '2h' } | ConvertTo-Json -Depth 5
  try {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/chat' -Method Post -ContentType 'application/json' -Body $body -TimeoutSec 120 | Out-Null
    $sw.Stop()
    Write-Host ("   warm-up done in {0}s" -f [math]::Round($sw.Elapsed.TotalSeconds, 1))
  } catch {
    Write-Host "   warm-up failed (will cold start on first claim): $($_.Exception.Message)"
  }
}

Push-Location $root
try {
  docker compose -f $compose up -d backend --no-deps | Out-Null
} finally {
  Pop-Location
}

# Wait until the API answers again.
$ok = $false
for ($i = 0; $i -lt 40; $i++) {
  Start-Sleep -Milliseconds 1500
  try {
    Invoke-WebRequest -Uri 'http://localhost/api/found-items?page=1&size=1' -UseBasicParsing -TimeoutSec 5 | Out-Null
    $ok = $true; break
  } catch { }
}
if (-not $ok) { Write-Host '!! backend did not answer in 60s, check: docker logs --tail 30 school-backend'; exit 1 }

Write-Host '   backend is up. effective config inside container:'
docker exec school-backend printenv AI_CONFIDENCE_ENABLED OLLAMA_MODEL AI_CONFIDENCE_DOUBLE_CHECK AI_CONFIDENCE_TIMEOUT_MS
Write-Host '   loaded models:'
try {
  (Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/ps' -TimeoutSec 5).models | ForEach-Object { "     {0}  size={1:N1}GB  expires={2}" -f $_.name, ($_.size / 1GB), $_.expires_at }
} catch { Write-Host '     (cannot query ollama ps)' }