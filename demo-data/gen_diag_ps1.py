# -*- coding: utf-8 -*-
"""诊断：为什么表里同时出现新旧文本"""
import io

ps = '''$ErrorActionPreference = 'Stop'
try { $excel = New-Object -ComObject Excel.Application } catch { $excel = New-Object -ComObject KET.Application }
$excel.Visible = $false
$excel.DisplayAlerts = $false
$wb = $excel.Workbooks.Open("C:\\Users\\KHRMJ\\Desktop\\流程(1)-对齐系统.xls")
$s1 = $wb.Worksheets.Item(1)
Write-Output ("A4 value = [" + $s1.Cells.Item(4, 1).Value2 + "]")
Write-Output ("A4 text  = [" + $s1.Cells.Item(4, 1).Text + "]")
Write-Output ("A4 chars = " + $s1.Cells.Item(4, 1).Characters().Count)
Write-Output ("A4 merge = " + $s1.Cells.Item(4, 1).MergeArea.Address)
Write-Output ("C11 value = [" + $s1.Cells.Item(11, 3).Value2 + "]")
Write-Output ("shapes = " + $s1.Shapes.Count)
foreach ($sh in $s1.Shapes) {
  $t = ""
  try { $t = $sh.TextFrame.Characters().Text } catch {}
  Write-Output ("shape: " + $sh.Name + " type=" + $sh.Type + " text=" + $t)
}
$wb.Close($false)
$excel.Quit()
[void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($excel)
'''

p = r'D:\codex\codex-data\schoollose\demo-data\diag_flow_xls.ps1'
io.open(p, 'w', encoding='utf-8-sig', newline='').write(ps)
print('diag ps1 written')
