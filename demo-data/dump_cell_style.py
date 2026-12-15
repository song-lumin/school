# -*- coding: utf-8 -*-
import xlrd

p = r'C:\Users\KHRMJ\Desktop\流程(1).xls'
wb = xlrd.open_workbook(p, formatting_info=True)
for name, rows in (('Sheet1', [(3, 0), (10, 2)]), ('Sheet2', [(5, 3), (7, 3), (7, 12)])):
    sh = wb.sheet_by_name(name)
    for r, c in rows:
        cell = sh.cell(r, c)
        xf = wb.xf_list[cell.xf_index]
        font = wb.font_list[xf.font_index]
        print('%s R%d C%d xf=%d font=%s h=%s bold=%s align_h=%s wrap=%s border=(%d,%d,%d,%d)' % (
            name, r + 1, c + 1, cell.xf_index, font.name, font.height, font.bold,
            xf.alignment.hor_align, xf.alignment.text_wrapped,
            xf.border.top_line_style, xf.border.bottom_line_style,
            xf.border.left_line_style, xf.border.right_line_style))
