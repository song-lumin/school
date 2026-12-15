# -*- coding: utf-8 -*-
"""实测：站点结案 → 待积分处置 → 系统执行（不改业务规则，只跑一遍链路）"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function Login($u) {
  $b = @{ username = $u; password = '123456' } | ConvertTo-Json
  $r = Invoke-RestMethod -Uri 'http://localhost/api/auth/login' -Method Post -ContentType 'application/json' -Body $b
  return $r.data.token
}

$tPoint = Login 'pointadmin1'
$tAdmin = Login 'admin'
$hp = @{ Authorization = "Bearer $tPoint" }
$ha = @{ Authorization = "Bearer $tAdmin" }

$list = Invoke-RestMethod -Uri 'http://localhost/api/disputes/point?page=1&size=20' -Headers $hp
'== 点位工单（全部状态）'
$list.data.records | ForEach-Object { "id=$($_.id) type=$($_.disputeType) status=$($_.status) item=$($_.itemTitle) verdict=$($_.siteVerdict)" }

'== 提交站点结论（工单 102 · 找不到物品 · NF_FOUND）'
$body = @{
  note = '15:20 到 3 宿舍区服务站核对，货架 A 区下方找到该物品，仍在原位，属认领人未看清货架。'
  verdict = 'NF_FOUND'
} | ConvertTo-Json
$r1 = Invoke-RestMethod -Uri 'http://localhost/api/disputes/102/point-check' -Method Put -Headers $hp -ContentType 'application/json' -Body $body
"提交结果: $($r1.message)"

'== 系统管理员待处置队列'
$q = Invoke-RestMethod -Uri 'http://localhost/api/disputes?status=4&page=1&size=20' -Headers $ha
$q.data.records | ForEach-Object { "id=$($_.id) status=$($_.status) verdict=$($_.siteVerdict) text=$($_.siteVerdictText) dispose=$($_.siteDispose) suggest=$($_.siteSuggestItems) review=$($_.needReview)" }

'== 系统执行积分处置（EXECUTE）'
$body2 = @{ action = 'EXECUTE'; note = '按站点结论：实物在站，不撤回任何积分，物品状态保持认领中，继续正常取件。' } | ConvertTo-Json
$r2 = Invoke-RestMethod -Uri 'http://localhost/api/disputes/102/credit-apply' -Method Put -Headers $ha -ContentType 'application/json' -Body $body2
"处置结果: $($r2.message)"

'== 结案后工单 102'
$d = Invoke-RestMethod -Uri 'http://localhost/api/disputes/102' -Headers $ha
"status=$($d.data.status) verdict=$($d.data.siteVerdict) text=$($d.data.siteVerdictText) actual=$($d.data.creditActualItems) handledAt=$($d.data.creditHandledAt)"
"handlerNote=$($d.data.handlerNote)"
