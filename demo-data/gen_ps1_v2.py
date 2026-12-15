# -*- coding: utf-8 -*-
"""从备份重建对齐版：Sheet1 数据在 B/D/F/H 列，Sheet2 在 B/C/D/E 列"""
import io

ps = '''$ErrorActionPreference = 'Stop'
$src = "C:\\Users\\KHRMJ\\Desktop\\流程(1)-改前备份-20261119.xls"
$out = "C:\\Users\\KHRMJ\\Desktop\\流程(1)-对齐系统.xls"
Remove-Item -LiteralPath $out -Force -ErrorAction SilentlyContinue
Copy-Item -LiteralPath $src -Destination $out -Force

try { $excel = New-Object -ComObject Excel.Application } catch { $excel = New-Object -ComObject KET.Application }
$excel.Visible = $false
$excel.DisplayAlerts = $false
$wb = $excel.Workbooks.Open($out)

$s1 = $wb.Worksheets.Item(1)
$s1.Cells.Item(4, 2).Value2 = "投递至指定投放点（待投放），站点核对后在站才公开失物帖"
$s1.Cells.Item(11, 4).Value2 = "2.不是，通知招领者，重开帖子接受新申请；排队锁定单一律作废（逐条站内信，需重新提交，满3次保持锁定）"

$s2 = $wb.Worksheets.Item(2)
$keep = "不收回（物品留在认领人，状态保持已领取/认领完成）"
$s2.Cells.Item(6, 5).Value2 = $keep
$s2.Cells.Item(7, 5).Value2 = $keep
$s2.Cells.Item(8, 5).Value2 = $keep
$s2.Cells.Item(8, 14).Value2 = "待归还 → 公开（损坏件已不走待归还，此步只处理误领/冒领件）"

$wb.Save()
$wb.ExportAsFixedFormat(0, "D:\\codex\\codex-data\\schoollose\\demo-data\\preview-flow-table3.pdf")
$wb.Close($false)
$excel.Quit()
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
Write-Output "rewritten"
'''

p = r'D:\codex\codex-data\schoollose\demo-data\write_flow_xls2.ps1'
io.open(p, 'w', encoding='utf-8-sig', newline='').write(ps)
print('ps1 v2 written')
