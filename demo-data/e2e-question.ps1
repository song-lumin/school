$ErrorActionPreference = 'Stop'
$base = 'http://localhost/api'

function AuthHeader($u, $p) {
  $body = @{ username = $u; password = $p } | ConvertTo-Json
  $res = Invoke-RestMethod -Uri "$base/auth/login" -Method Post -ContentType 'application/json' -Body $body
  return @{ Authorization = 'Bearer ' + $res.data.token }
}

function Call($method, $path, $headers, $body) {
  try {
    if ($body) {
      $json = $body | ConvertTo-Json -Depth 6
      $r = Invoke-WebRequest -Uri "$base$path" -Method $method -Headers $headers -ContentType 'application/json' -Body $json -UseBasicParsing
    } else {
      $r = Invoke-WebRequest -Uri "$base$path" -Method $method -Headers $headers -UseBasicParsing
    }
    return @{ http = [int]$r.StatusCode; body = $r.Content }
  } catch {
    $resp = $_.Exception.Response
    if ($resp -ne $null) {
      $code = [int]$resp.StatusCode
      $sr = New-Object System.IO.StreamReader($resp.GetResponseStream())
      return @{ http = $code; body = $sr.ReadToEnd() }
    }
    return @{ http = -1; body = $_.Exception.Message }
  }
}

$pa1 = AuthHeader 'pointadmin1' '123456'
$pa2 = AuthHeader 'pointadmin2' '123456'
$stu = AuthHeader 'user1' '123456'

# 0) 现状：item6 在点位3、状态1
$inv = Call 'GET' '/drop-points/3/inventory' $pa1 $null
$data = ($inv.body | ConvertFrom-Json).data
$target = $data | Where-Object { $_.item.id -eq 6 }
if ($target -eq $null) { "SETUP-FAIL item6 not in point3"; exit 1 }
$origQ = $target.item.claimQuestion
$origA = $target.item.referenceAnswer
"SETUP item6 status=$($target.item.itemStatus) q=$origQ a=$origA"

# 1) 学生改题 -> 403
$r1 = Call 'PUT' '/drop-points/3/items/6/question' $stu @{ claimQuestion = 'x'; referenceAnswer = 'y' }
"[1] student update -> http=$($r1.http)"

# 2) 跨点位管理员改题 -> 400/403
$r2 = Call 'PUT' '/drop-points/3/items/6/question' $pa2 @{ claimQuestion = 'x'; referenceAnswer = 'y' }
"[2] other point admin -> http=$($r2.http) body=$($r2.body)"

# 3) 空答案 -> 400
$r3 = Call 'PUT' '/drop-points/3/items/6/question' $pa1 @{ claimQuestion = 'this is a new question'; referenceAnswer = '   ' }
"[3] blank answer -> http=$($r3.http) body=$($r3.body)"

# 4) 正常改题 -> 200
$r4 = Call 'PUT' '/drop-points/3/items/6/question' $pa1 @{ claimQuestion = 'E2E-Q1 what is inside the card holder'; referenceAnswer = 'E2E-A1 a photo of the dorm room' }
"[4] point admin update -> http=$($r4.http) body=$($r4.body)"

# 5) 复核已生效
$inv2 = Call 'GET' '/drop-points/3/inventory' $pa1 $null
$t2 = ($inv2.body | ConvertFrom-Json).data | Where-Object { $_.item.id -eq 6 }
"[5] after update q=$($t2.item.claimQuestion) a=$($t2.item.referenceAnswer)"

# 6) 有在审申请时改题 -> 409（item203 是体育馆点位3 的历史件，用 item6 直接造一条申请太麻烦，
#    这里改用：先在 item6 上交一条申请，再改题应被拦，然后驳回该申请清理）
$app = Call 'POST' '/claims' $stu @{ itemId = 6; answer = 'E2E temporary answer for lock test' }
$appId = ($app.body | ConvertFrom-Json).data.id
"[6a] create claim -> http=$($app.http) applyId=$appId"
$r6 = Call 'PUT' '/drop-points/3/items/6/question' $pa1 @{ claimQuestion = 'E2E-Q2 changed while pending'; referenceAnswer = 'E2E-A2 x' }
"[6b] update while pending -> http=$($r6.http) body=$($r6.body)"

# 7) 驳回临时申请，恢复原题
$r7 = Call 'PUT' "/claims/$appId/reject" $pa1 @{ rejectReason = 'E2E cleanup' }
"[7] reject temp claim -> http=$($r7.http)"

# 8) 恢复原题原答案
$restore = @{ claimQuestion = $origQ; referenceAnswer = $origA }
$r8 = Call 'PUT' '/drop-points/3/items/6/question' $pa1 $restore
"[8] restore -> http=$($r8.http) body=$($r8.body)"
$inv3 = Call 'GET' '/drop-points/3/inventory' $pa1 $null
$t3 = ($inv3.body | ConvertFrom-Json).data | Where-Object { $_.item.id -eq 6 }
"[9] final restore q=$($t3.item.claimQuestion) a=$($t3.item.referenceAnswer)"