# -*- coding: utf-8 -*-
import xlrd

P = r'C:\Users\KHRMJ\Desktop\流程(1).xls'
wb = xlrd.open_workbook(P)
print('sheets:', wb.sheet_names())
for name in wb.sheet_names():
    sh = wb.sheet_by_name(name)
    print('\n===== %s  (%d rows x %d cols) =====' % (name, sh.nrows, sh.ncols))
    for r in range(sh.nrows):
        vals = []
        for c in range(sh.ncols):
            v = sh.cell_value(r, c)
            if isinstance(v, float) and v == int(v):
                v = int(v)
            v = str(v).replace('\n', ' / ').strip()
            if v:
                vals.append('[%d]%s' % (c, v))
        if vals:
            print('R%d: %s' % (r + 1, ' | '.join(vals)))
