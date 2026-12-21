$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Net.Http

$base = 'http://localhost/api'
$client = New-Object System.Net.Http.HttpClient
$client.Timeout = [TimeSpan]::FromSeconds(30)

function PostJson($url, $json) {
  $content = New-Object System.Net.Http.StringContent($json, [System.Text.Encoding]::UTF8, 'application/json')
  $task = $client.PostAsync($url, $content)
  $task.Wait()
  $body = $task.Result.Content.ReadAsStringAsync()
  $body.Wait()
  return $body.Result
}

function PutJson($url, $json, $token) {
  $req = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Put, $url)
  $req.Headers.Add('Authorization', 'Bearer ' + $token)
  $req.Content = New-Object System.Net.Http.StringContent($json, [System.Text.Encoding]::UTF8, 'application/json')
  $task = $client.SendAsync($req)
  $task.Wait()
  $bodyTask = $task.Result.Content.ReadAsStringAsync()
  $bodyTask.Wait()
  return @{ status = [int]$task.Result.StatusCode; body = $bodyTask.Result }
}

function GetJson($url, $token) {
  $req = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Get, $url)
  $req.Headers.Add('Authorization', 'Bearer ' + $token)
  $task = $client.SendAsync($req)
  $task.Wait()
  $bodyTask = $task.Result.Content.ReadAsStringAsync()
  $bodyTask.Wait()
  return $bodyTask.Result
}

$loginBody = '{"username":"pointadmin1","password":"123456"}'
$login = PostJson "$base/auth/login" $loginBody | ConvertFrom-Json
$token = $login.data.token

$payload = [System.IO.File]::ReadAllText('D:\codex\codex-data\schoollose\demo-data\item6_restore.json', [System.Text.Encoding]::UTF8)
$expected = $payload | ConvertFrom-Json

$put = PutJson "$base/drop-points/3/items/6/question" $payload $token
"PUT status=$($put.status)"

$inv = GetJson "$base/drop-points/3/inventory" $token | ConvertFrom-Json
$row = $inv.data | Where-Object { $_.item.id -eq 6 }
$qOk = ($row.item.claimQuestion -eq $expected.claimQuestion)
$aOk = ($row.item.referenceAnswer -eq $expected.referenceAnswer)
"RESTORE questionMatch=$qOk answerMatch=$aOk"
"q_len=$($row.item.claimQuestion.Length) a_len=$($row.item.referenceAnswer.Length)"

# 顺带验证：已有待审申请的 item206（认领中）改题会被拦
$r206 = PutJson "$base/drop-points/3/items/206/question" $payload $token
"206 (claiming, pending apply) -> status=$($r206.status) body=$($r206.body)"