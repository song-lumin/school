# -*- coding: utf-8 -*-
import xlrd

p = r'C:\Users\KHRMJ\Desktop\流程(1).xls'
wb = xlrd.open_workbook(p, formatting_info=True)
for name in ('Sheet1', 'Sheet2'):
    sh = wb.sheet_by_name(name)
    print('==', name, 'nrows', sh.nrows)
    print('col widths:', [(i, sh.colinfo_map[i].width if i in sh.colinfo_map else None) for i in range(sh.ncols)][:16])
    print('row heights:', [(r + 1, sh.rowinfo_map[r].height) for r in range(sh.nrows) if r in sh.rowinfo_map])
