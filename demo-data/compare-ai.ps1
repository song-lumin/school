# Run the five standard answers against item6 and append a section to demo-data\ai-compare-raw.md
# Chinese text is rendered by render-ai-compare.py so the console code page cannot mangle it.
# Usage: .\demo-data\compare-ai.ps1 -Label '3b single'
param(
  [Parameter(Mandatory = $true)][string]$Label,
  [string]$Base = 'http://localhost/api'
)
$ErrorActionPreference = 'Stop'
$root = 'D:\codex\codex-data\schoollose'
$casesFile = Join-Path $root 'demo-data\confidence_cases.json'

function Auth($u) {
  $b = @{ username = $u; password = '123456' } | ConvertTo-Json
  $r = Invoke-RestMethod -Uri "$Base/auth/login" -Method Post -ContentType 'application/json' -Body $b
  return @{ Authorization = 'Bearer ' + $r.data.token }
}
function PostJson($path, $h, $body) {
  $bytes = [System.Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Depth 6))
  $resp = Invoke-WebRequest -Uri "$Base$path" -Method Post -Headers $h -ContentType 'application/json; charset=utf-8' -Body $bytes -UseBasicParsing
  return [System.Text.Encoding]::UTF8.GetString($resp.RawContentStream.ToArray()) | ConvertFrom-Json
}
function ResetApply() {
  docker exec school-mysql mysql -uroot -proot123456 -e "DELETE FROM claim_apply WHERE item_id = 6;" school_lost_found | Out-Null
  docker exec school-redis redis-cli -a redis123456 --no-auth-warning FLUSHDB | Out-Null
  Start-Sleep -Seconds 6
}

$cfgModel  = (docker exec school-backend printenv OLLAMA_MODEL).Trim()
$cfgDouble = (docker exec school-backend printenv AI_CONFIDENCE_DOUBLE_CHECK).Trim()
$cfgEnable = (docker exec school-backend printenv AI_CONFIDENCE_ENABLED).Trim()

$u1 = Auth 'user1'
$cases = [System.IO.File]::ReadAllText($casesFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json

$rows = @()
foreach ($c in $cases) {
  ResetApply
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $res = PostJson '/claims' $u1 @{ itemId = 6; answer = $c.ans }
  $sw.Stop()
  $sec = [math]::Round($sw.Elapsed.TotalSeconds, 1)
  if ($null -eq $res.data) {
    $row = [ordered]@{ case = $c.tag; score = "ERR($($res.code))"; low = '-'; source = '-'; secs = $sec; reason = $res.message }
  } else {
    $row = [ordered]@{
      case   = $c.tag
      score  = $res.data.confidenceScore
      low    = $res.data.lowConfidence
      source = $res.data.confidenceSource
      secs   = $sec
      reason = $res.data.confidenceReason
    }
  }
  $rows += [pscustomobject]$row
  Write-Host ("{0,-18} score={1,-5} low={2,-5} source={3,-5} {4}s" -f $row.case, $row.score, $row.low, $row.source, $sec)
}
ResetApply

$log = [ordered]@{
  label       = $Label
  model       = $cfgModel
  doubleCheck = $cfgDouble
  enabled     = $cfgEnable
  ts          = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  rows        = $rows
}
$jsonPath = Join-Path $root ("demo-data\ai-compare-" + ($Label -replace '[^\w\-]', '_') + '.json')
[System.IO.File]::WriteAllText($jsonPath, ($log | ConvertTo-Json -Depth 6), [System.Text.Encoding]::UTF8)

$py = $null
foreach ($cand in @('python', 'python3', 'D:\Program Files\Python310\python.exe')) {
  try {
    & $cand -c "print(1)" 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $py = $cand; break }
  } catch { }
}
if ($py) {
  & $py (Join-Path $root 'demo-data\render-ai-compare.py') $jsonPath
} else {
  Write-Host "python not found; raw json kept at $jsonPath"
}