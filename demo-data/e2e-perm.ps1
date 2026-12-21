$base = 'http://localhost/api'
function AuthHeader($t) { @{ Authorization = "Bearer $t" } }
function Login($u) { (Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType 'application/json' -Body (@{username=$u;password='123456'}|ConvertTo-Json)).data.token }

$founder = Login 'user1'
$claimer = Login 'user2'
$pointad = Login 'pointadmin1'

# A) duplicate intake on a finished item -> expect code 400/403 in body
$dup = Invoke-RestMethod -Method Put -Uri "$base/drop-points/1/items/9309/intake" -Headers (AuthHeader $pointad) -ContentType 'application/json' -Body (@{claimQuestion='x';referenceAnswer='y'}|ConvertTo-Json)
Write-Output ("[A] duplicate intake -> code=" + $dup.code + " msg=" + $dup.message)

# B) founder tries to approve a pending claim -> expect code 403 in body
$title = 'E2E perm ' + (Get-Random -Maximum 9999)
$pub = Invoke-RestMethod -Method Post -Uri "$base/found-items" -Headers (AuthHeader $founder) -ContentType 'application/json' -Body (@{title=$title;foundLocation='Lib';dropPointId=1;foundTime=(Get-Date).ToString('yyyy-MM-dd')+'T09:00:00';foundTimePrecision=0}|ConvertTo-Json)
$iid = $pub.data.id
Invoke-RestMethod -Method Put -Uri "$base/found-items/$iid/mark-placed" -Headers (AuthHeader $founder) | Out-Null
$ok = Invoke-RestMethod -Method Put -Uri "$base/drop-points/1/items/$iid/intake" -Headers (AuthHeader $pointad) -ContentType 'application/json' -Body (@{claimQuestion='Color?';referenceAnswer='black'}|ConvertTo-Json)
Write-Output ("[B] intake -> code=" + $ok.code + " msg=" + $ok.message)
$ap = Invoke-RestMethod -Method Post -Uri "$base/claims" -Headers (AuthHeader $claimer) -ContentType 'application/json' -Body (@{itemId=$iid;answer='black'}|ConvertTo-Json)
$aid = $ap.data.id
$bad = Invoke-RestMethod -Method Put -Uri "$base/claims/$aid/approve" -Headers (AuthHeader $founder)
Write-Output ("[B] founder approve -> code=" + $bad.code + " msg=" + $bad.message)

# C) founder can still read claims of own item (read-only view)
$view = Invoke-RestMethod -Uri "$base/claims?itemId=$iid&page=1&size=10" -Headers (AuthHeader $founder)
Write-Output ("[C] founder read claims -> code=" + $view.code + " total=" + $view.data.total)

# D) point admin of ANOTHER point must not see this item's claims
$other = Login 'pointadmin2'
$v2 = Invoke-RestMethod -Uri "$base/claims?itemId=$iid&page=1&size=10" -Headers (AuthHeader $other)
Write-Output ("[D] other point admin read -> code=" + $v2.code + " msg=" + $v2.message)

# E) point admin of ANOTHER point must not intake this item
$i2 = Invoke-RestMethod -Method Put -Uri "$base/drop-points/2/items/$iid/intake" -Headers (AuthHeader $other) -ContentType 'application/json' -Body (@{claimQuestion='x';referenceAnswer='y'}|ConvertTo-Json)
Write-Output ("[E] wrong point intake -> code=" + $i2.code + " msg=" + $i2.message)

# F) publish without images / without category is allowed now
Write-Output ("[F] published item without image or category: " + $iid + " status=" + $pub.data.itemStatus + " category=" + $pub.data.category)

# G) drop draft limit: sixth pending draft should be refused (5 cap)
$codes = @()
for ($i = 0; $i -lt 6; $i++) {
  $r = Invoke-RestMethod -Method Post -Uri "$base/found-items" -Headers (AuthHeader $claimer) -ContentType 'application/json' -Body (@{title="draft $i "+([guid]::NewGuid().ToString().Substring(0,4));foundLocation='Lib';dropPointId=1;foundTime=(Get-Date).ToString('yyyy-MM-dd')+'T09:00:00';foundTimePrecision=0}|ConvertTo-Json)
  $codes += $r.code
}
Write-Output ("[G] draft cap sequence -> " + ($codes -join ','))