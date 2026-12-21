# -*- coding: utf-8 -*-
import io

# ---------- 后端：损坏件结论去向改为作废 ----------
BP = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(BP, encoding='utf-8').read()

old = '''        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type) || TYPE_ITEM_DAMAGED.equals(type)) {
            return "RETURNING";
        }'''
new = '''        // 损坏件：实物由站点线下收回，但收回后只能作废归档，绝不回公开池（否则下一个人领到还是坏的）
        if (TYPE_ITEM_DAMAGED.equals(type)) {
            return "VOIDED";
        }
        // 误领 / 冒领：本次成交无效，物品收回后重新公开，让真失主继续认领
        if (TYPE_ITEM_MISMATCH.equals(type) || TYPE_FALSE_CLAIM.equals(type)) {
            return "RETURNING";
        }'''
assert old in s
s = s.replace(old, new, 1)

# 处置单拼接去掉重复句号
old2 = '''                                + punishTextOf(verdict)
                                + "。现场情况：" + dispute.getPointCheckNote()'''
new2 = '''                                + punishTextOf(verdict)
                                + "。现场情况：" + trimDot(dispute.getPointCheckNote())'''
assert old2 in s
s = s.replace(old2, new2, 1)

# 新增 trimDot
anchor = '''    /** 结论附带的固定处罚'''
add = '''    private String trimDot(String text) {
        if (text == null) {
            return "";
        }
        String t = text.trim();
        while (t.endsWith("。") || t.endsWith(".")) {
            t = t.substring(0, t.length() - 1);
        }
        return t;
    }

    /** 结论附带的固定处罚'''
assert anchor in s
s = s.replace(anchor, add, 1)

io.open(BP, 'w', encoding='utf-8', newline='').write(s)
print('backend dispose fixed')

# ---------- 前端：损坏三项的 dispose 改 VOIDED ----------
TP = r'D:\codex\codex-data\schoollose\frontend\src\types\index.ts'
t = io.open(TP, encoding='utf-8').read()
count = 0
for label in ['损坏 · 认领人责任', '损坏 · 发布人责任', '损坏 · 站点保管责任', '损坏 · 不可抗力']:
    idx = t.find(label)
    assert idx > 0, label
    # 该行内把 dispose: 'RETURNING' 换成 'VOIDED'
    line_end = t.find('\n', idx)
    seg_start = t.rfind('\n', 0, idx)
    seg = t[seg_start:line_end]
    assert "dispose: 'RETURNING'" in seg, seg
    t = t[:seg_start] + seg.replace("dispose: 'RETURNING'", "dispose: 'VOIDED'") + t[line_end:]
    count += 1
print('frontend damage dispose updated:', count)
io.open(TP, 'w', encoding='utf-8', newline='').write(t)
