$ErrorActionPreference = 'Stop'
$base = 'http://localhost/api'

function Login($u) {
  $r = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType 'application/json' `
    -Body (@{ username = $u; password = '123456' } | ConvertTo-Json)
  return $r.data.token
}
function AuthHeader($t) { return @{ Authorization = "Bearer $t" } }
function Credit($t) { (Invoke-RestMethod -Uri "$base/credits/me" -Headers (AuthHeader $t)).data }
function Status($e) { try { return $e.Exception.Response.StatusCode.value__ } catch { return 'unknown' } }

$founder = Login 'user1'
$claimer = Login 'user2'
$pointad = Login 'pointadmin1'

$beforeFounder = Credit $founder
$beforeClaimer = Credit $claimer
Write-Output "[init] founder=$beforeFounder claimer=$beforeClaimer"

$title = "E2E cup " + (Get-Random -Maximum 9999)
$body = @{
  title              = $title
  foundLocation      = 'Library 3F desk A12'
  dropPointId        = 1
  foundTime          = (Get-Date).ToString('yyyy-MM-dd') + 'T09:30:00'
  foundTimePrecision = 0
  perishable         = 0
} | ConvertTo-Json
$pub = Invoke-RestMethod -Method Post -Uri "$base/found-items" -Headers (AuthHeader $founder) -ContentType 'application/json' -Body $body
$itemId = $pub.data.id
Write-Output "[1] publish ok item=$itemId status=$($pub.data.itemStatus)"

Invoke-RestMethod -Method Put -Uri "$base/found-items/$itemId/mark-placed" -Headers (AuthHeader $founder) | Out-Null
Write-Output "[2] mark-placed ok"

$intake = @{
  category        = 'Life'
  claimQuestion   = 'What word is on the sticker?'
  referenceAnswer = 'Zhang'
  isValuable      = 0
  perishable      = 0
} | ConvertTo-Json
$in = Invoke-RestMethod -Method Put -Uri "$base/drop-points/1/items/$itemId/intake" -Headers (AuthHeader $pointad) -ContentType 'application/json' -Body $intake
Write-Output "[3] intake: $($in.data)"
$afterIntake = Credit $founder
Write-Output "[3] founder credit $beforeFounder -> $afterIntake"

$detail = (Invoke-RestMethod -Uri "$base/found-items/$itemId" -Headers (AuthHeader $claimer)).data
Write-Output "[4] student view status=$($detail.itemStatus) question=$($detail.claimQuestion)"

$applyBody = @{ itemId = $itemId; answer = 'It is Zhang' } | ConvertTo-Json
$ap = Invoke-RestMethod -Method Post -Uri "$base/claims" -Headers (AuthHeader $claimer) -ContentType 'application/json' -Body $applyBody
$applyId = $ap.data.id
Write-Output "[5] apply=$applyId status=$($ap.data.applyStatus) confidence=$($ap.data.confidenceScore)"

try {
  Invoke-RestMethod -Method Put -Uri "$base/claims/$applyId/approve" -Headers (AuthHeader $founder) | Out-Null
  Write-Output "[6] FAIL founder was able to approve"
} catch {
  Write-Output "[6] founder approve blocked http=$(Status $_)"
}

$review = (Invoke-RestMethod -Uri "$base/claims/review?status=0&page=1&size=50" -Headers (AuthHeader $pointad)).data
$hit = $review.records | Where-Object { $_.id -eq $applyId }
Write-Output "[7] point review sees it: $([bool]$hit)"
Invoke-RestMethod -Method Put -Uri "$base/claims/$applyId/approve" -Headers (AuthHeader $pointad) | Out-Null
Write-Output "[7] point approved"

$pickBody = @{ pickupPhoto = '/uploads/mouse.jpg'; pickupSignature = 'Li' } | ConvertTo-Json
Invoke-RestMethod -Method Put -Uri "$base/claims/$applyId/pickup" -Headers (AuthHeader $claimer) -ContentType 'application/json' -Body $pickBody | Out-Null
$finalFounder = Credit $founder
$finalClaimer = Credit $claimer
Write-Output "[8] pickup done founder $afterIntake -> $finalFounder (expect +3), claimer $beforeClaimer -> $finalClaimer (expect +1)"

try {
  Invoke-RestMethod -Method Put -Uri "$base/drop-points/1/items/$itemId/intake" -Headers (AuthHeader $pointad) -ContentType 'application/json' -Body $intake | Out-Null
  Write-Output "[9] FAIL duplicate intake accepted"
} catch { Write-Output "[9] duplicate intake blocked http=$(Status $_)" }

$title2 = "E2E pending " + (Get-Random -Maximum 9999)
$body2 = @{
  title              = $title2
  foundLocation      = 'Teaching B'
  dropPointId        = 1
  foundTime          = (Get-Date).ToString('yyyy-MM-dd') + 'T08:00:00'
  foundTimePrecision = 3
} | ConvertTo-Json
$pub2 = Invoke-RestMethod -Method Post -Uri "$base/found-items" -Headers (AuthHeader $founder) -ContentType 'application/json' -Body $body2
$item2 = $pub2.data.id
Invoke-RestMethod -Method Put -Uri "$base/found-items/$item2/mark-placed" -Headers (AuthHeader $founder) | Out-Null
$bad = @{ claimQuestion = ''; referenceAnswer = '' } | ConvertTo-Json
try {
  Invoke-RestMethod -Method Put -Uri "$base/drop-points/1/items/$item2/intake" -Headers (AuthHeader $pointad) -ContentType 'application/json' -Body $bad | Out-Null
  Write-Output "[10] FAIL empty question accepted"
} catch { Write-Output "[10] empty question blocked http=$(Status $_)" }

Write-Output "[done] item $item2 left in pending-intake for UI demo"
