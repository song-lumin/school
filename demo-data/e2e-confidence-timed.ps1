param(
  [string]$Base = 'http://localhost/api'
)
$ErrorActionPreference = 'Stop'
$casesFile = 'D:\codex\codex-data\schoollose\demo-data\confidence_cases.json'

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

$u1 = Auth 'user1'
$cases = [System.IO.File]::ReadAllText($casesFile, [System.Text.Encoding]::UTF8) | ConvertFrom-Json

foreach ($c in $cases) {
  ResetApply
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $res = PostJson '/claims' $u1 @{ itemId = 6; answer = $c.ans }
  $sw.Stop()
  $sec = [math]::Round($sw.Elapsed.TotalSeconds, 1)
  if ($null -eq $res.data) {
    "{0} len={1} RESP code={2} {3}s" -f $c.tag, $c.ans.Length, $res.code, $sec
  } else {
    "{0} len={1} score={2} low={3} source={4} {5}s`n    reason={6}" -f $c.tag, $c.ans.Length, $res.data.confidenceScore, $res.data.lowConfidence, $res.data.confidenceSource, $sec, $res.data.confidenceReason
  }
}

ResetApply