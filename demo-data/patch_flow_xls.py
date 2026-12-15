# -*- coding: utf-8 -*-
"""把三条定稿写进桌面流程表（保留原格式，仅换文本）"""
import xlrd
import xlwt
from xlutils.copy import copy

SRC = r'C:\Users\KHRMJ\Desktop\流程(1).xls'
OUT = r'C:\Users\KHRMJ\Desktop\流程(1)-对齐系统.xls'

rb = xlrd.open_workbook(SRC, formatting_info=True)
wb = copy(rb)

s1 = wb.get_sheet(0)
s2 = wb.get_sheet(1)

# Sheet1 原样式：宋体 12pt、左对齐、无边框、不换行（沿用原溢出排版）
style1 = xlwt.easyxf('font: name 宋体, height 240; align: horiz left;')
# Sheet2 原样式：宋体 12pt、左对齐、自动换行、细边框、垂直居中
style2 = xlwt.easyxf(
    'font: name 宋体, height 240; align: horiz left, vert centre, wrap on;'
    'borders: left thin, right thin, top thin, bottom thin,')

# --- Sheet1 R4 C1（行3 列0）、R11 C3（行10 列2）
s1.write(3, 0, '投递至指定投放点（待投放），站点核对后在站才公开失物帖', style1)
s1.write(10, 2, '2.不是，通知招领者，重开帖子接受新申请；排队锁定单一律作废（逐条站内信，需重新提交，满3次保持锁定）', style1)

# --- Sheet2 #2 #3 #4 的物品去向（行5/6/7 列3），#15 物品（行7 列12）
keep = '不收回（物品留在认领人，状态保持已领取/认领完成）'
for r in (5, 6, 7):
    s2.write(r, 3, keep, style2)
s2.write(7, 12, '待归还 → 公开（损坏件已不走待归还，此步只处理误领/冒领件）', style2)

# 行高微调，避免换行后文字被裁
s2.row(5).height = 2100
s2.row(6).height = 2600
s2.row(7).height = 2000
s2.row(8).height = 1900

wb.save(OUT)
print('written')

# 回读校验
chk = xlrd.open_workbook(OUT)
c1 = chk.sheet_by_name('Sheet1')
c2 = chk.sheet_by_name('Sheet2')
print('Sheet1 R4C1:', c1.cell_value(3, 0))
print('Sheet1 R11C3:', c1.cell_value(10, 2))
for r in (5, 6, 7):
    print('Sheet2 R%d C4:' % (r + 1), c2.cell_value(r, 3))
print('Sheet2 R8C13:', c2.cell_value(7, 12))
print('sheet names:', chk.sheet_names(), 'Sheet1 rows:', c1.nrows, 'Sheet2 rows:', c2.nrows)
