# -*- coding: utf-8 -*-
import io
p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\DropPointService.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
old = "import com.school.lostfound.vo.InventoryItemVO;\n"
assert t.count(old) == 1
if "vo.LostItemVO" not in t:
    t = t.replace(old, old + "import com.school.lostfound.vo.LostItemVO;\n")
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
