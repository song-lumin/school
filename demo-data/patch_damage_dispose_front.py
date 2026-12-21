# -*- coding: utf-8 -*-
import io

TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()

pairs = [
    ("{ value: 'DAMAGE_CLAIMER',", "损坏 · 认领人责任"),
    ("{ value: 'DAMAGE_PUBLISHER',", "损坏 · 发布人责任"),
    ("{ value: 'DAMAGE_SITE',", "损坏 · 站点责任"),
    ("{ value: 'DAMAGE_MAJEURE',", "损坏 · 不可抗力"),
]
for key, name in pairs:
    i = t.find(key)
    assert i > 0, name
    e = t.find('\n', i)
    seg = t[i:e]
    assert "dispose: 'RETURNING'" in seg, seg
    t = t[:i] + seg.replace("dispose: 'RETURNING'", "dispose: 'VOIDED'") + t[e:]
    print('OK', name)

io.open(TP, 'w', encoding='utf-8', newline='').write(t)
print('frontend damage dispose -> VOIDED')
