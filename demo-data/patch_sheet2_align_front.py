# -*- coding: utf-8 -*-
import io

TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()

for key in ["{ value: 'DAMAGE_CLAIMER',", "{ value: 'DAMAGE_PUBLISHER',", "{ value: 'DAMAGE_SITE',", "{ value: 'DAMAGE_MAJEURE',"]:
    i = t.find(key)
    assert i > 0, key
    e = t.find('\n', i)
    seg = t[i:e]
    assert "dispose: 'VOIDED'" in seg, seg
    t = t[:i] + seg.replace("dispose: 'VOIDED'", "dispose: 'RETURNING'") + t[e:]
    print('OK', key)

old = "{ value: 'NF_NOT_DELIVERED', label: '从未实际投放（虚假招领）', dispose: 'VOIDED', items: ['PUBLISH_PICKUP', 'FORWARD'], extra: '另按规则扣发布人 2 分' }"
new = "{ value: 'NF_NOT_DELIVERED', label: '从未实际投放（虚假招领）', dispose: 'VOIDED', items: ['PUBLISH_CHECK'], extra: '另按规则扣发布人 2 分' }"
assert old in t
t = t.replace(old, new, 1)
print('OK NF_NOT_DELIVERED items')

io.open(TP, 'w', encoding='utf-8', newline='').write(t)
print('frontend aligned')
