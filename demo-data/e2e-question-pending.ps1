$ErrorActionPreference = 'Stop'
$base = 'http://localhost/api'

function Auth($u) {
  $b = @{ username = $u; password = '123456' } | ConvertTo-Json
  $r = Invoke-RestMethod -Uri "$base/auth/login" -Method Post -ContentType 'application/json' -Body $b
  return @{ Authorization = 'Bearer ' + $r.data.token }
}
function J($method, $path, $h, $body) {
  $p = @{ Uri = "$base$path"; Method = $method; Headers = $h; UseBasicParsing = $true }
  if ($body) { $p.ContentType = 'application/json'; $p.Body = ($body | ConvertTo-Json -Depth 6) }
  $r = Invoke-WebRequest @p
  return $r.Content
}

$pa = Auth 'pointadmin1'
$u5 = Auth 'user5'
$u2 = Auth 'user2'

$now = (Get-Date).AddHours(-1).ToString('yyyy-MM-ddTHH:mm:ss')
$pub = J 'POST' '/found-items' $u5 @{ title = 'E2E question pending test'; category = 'Other'; foundLocation = 'demo corner'; dropPointId = 1; foundTime = $now } | ConvertFrom-Json
$id = $pub.data.id
"publish item=$id status=$($pub.data.itemStatus)"

J 'PUT' "/found-items/$id/mark-placed" $u5 $null | Out-Null
$intake = J 'PUT' "/drop-points/1/items/$id/intake" $pa @{ claimQuestion = 'Q-before-change'; referenceAnswer = 'A-before-change'; isValuable = 0 } | ConvertFrom-Json
"intake code=$($intake.code)"

$claim = J 'POST' '/claims' $u2 @{ itemId = $id; answer = 'my answer text' } | ConvertFrom-Json
"claim applyId=$($claim.data.id) code=$($claim.code)"

$r = J 'PUT' "/drop-points/1/items/$id/question" $pa @{ claimQuestion = 'Q-after-change'; referenceAnswer = 'A-after-change' } | ConvertFrom-Json
"CHANGE-WHILE-PENDING code=$($r.code) msg=$($r.message)"

J 'PUT' "/claims/$($claim.data.id)/reject" $pa @{ rejectReason = 'E2E cleanup' } | Out-Null

$r2 = J 'PUT' "/drop-points/1/items/$id/question" $pa @{ claimQuestion = 'Q-after-change'; referenceAnswer = 'A-after-change' } | ConvertFrom-Json
"CHANGE-AFTER-REJECT code=$($r2.code)"

"NEW_ITEM_ID=$id"