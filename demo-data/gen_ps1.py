# -*- coding: utf-8 -*-
"""用 Excel COM 写回流程表（保留原格式，无富文本残留）"""
import io

ps = '''$ErrorActionPreference = 'Stop'
$src = "C:\\Users\\KHRMJ\\Desktop\\流程(1)-改前备份-20261119.xls"
$out = "C:\\Users\\KHRMJ\\Desktop\\流程(1)-对齐系统.xls"
Copy-Item -LiteralPath $src -Destination $out -Force

try { $excel = New-Object -ComObject Excel.Application } catch { $excel = New-Object -ComObject KET.Application }
$excel.Visible = $false
$excel.DisplayAlerts = $false
$wb = $excel.Workbooks.Open($out)

$s1 = $wb.Worksheets.Item(1)
$s1.Cells.Item(4, 1).Value2 = "投递至指定投放点（待投放），站点核对后在站才公开失物帖"
$s1.Cells.Item(11, 3).Value2 = "2.不是，通知招领者，重开帖子接受新申请；排队锁定单一律作废（逐条站内信，需重新提交，满3次保持锁定）"

$s2 = $wb.Worksheets.Item(2)
$keep = "不收回（物品留在认领人，状态保持已领取/认领完成）"
$s2.Cells.Item(6, 4).Value2 = $keep
$s2.Cells.Item(7, 4).Value2 = $keep
$s2.Cells.Item(8, 4).Value2 = $keep
$s2.Cells.Item(8, 13).Value2 = "待归还 → 公开（损坏件已不走待归还，此步只处理误领/冒领件）"

$wb.Save()
$wb.ExportAsFixedFormat(0, "D:\\codex\\codex-data\\schoollose\\demo-data\\preview-flow-table2.pdf")
$wb.Close($false)
$excel.Quit()
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
Write-Output "xls rewritten by excel"
'''

p = r'D:\codex\codex-data\schoollose\demo-data\write_flow_xls.ps1'
io.open(p, 'w', encoding='utf-8-sig', newline='').write(ps)
print('ps1 written')
