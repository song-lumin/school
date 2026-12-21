# -*- coding: utf-8 -*-
"""处置积分弹窗：丢失单写明「取件未完成、领取分未发放」，避免误以为要回滚"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

# 1) 站点建议回滚一行：丢失单空回滚时说明原因
old = """          {{ handling.siteSuggestItems
            ? handling.siteSuggestItems.split(',').map(i => CREDIT_ITEM_LABELS[i] || i).join('、')
            : '无需回滚' }}
"""
assert t.count(old) == 1, t.count(old)
new = """          {{ handling.siteSuggestItems
            ? handling.siteSuggestItems.split(',').map(i => CREDIT_ITEM_LABELS[i] || i).join('、')
            : (handling.disputeType === 'ITEM_NOT_FOUND'
              ? '无需回滚 · 取件未完成，认领 +1 / 拾获 +3 / 转发 +1 都还没发放'
              : '无需回滚') }}
"""
t = t.replace(old, new)

# 2) 预填处置说明
old2 = """      : (row.siteDispose === 'LOST'
        ? '按站点结论执行：本单无需回滚积分，确认后工单结案·通过；物品留在「丢失管理」未找回，找回后按线下自取处理。'
        : '按站点结论执行：本单无需回滚积分，确认结案。')
"""
assert t.count(old2) == 1, t.count(old2)
new2 = """      : (row.disputeType === 'ITEM_NOT_FOUND'
        ? '按站点结论执行：本次未完成取件，认领 +1 / 拾获 +3 / 转发 +1 都还没发放，无需回滚；确认后工单结案，物品留在「丢失管理」，找回后线下自取。'
        : '按站点结论执行：本单无需回滚积分，确认结案。')
"""
t = t.replace(old2, new2)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('credit dialog wording ok')
