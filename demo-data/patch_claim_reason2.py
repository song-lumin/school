# -*- coding: utf-8 -*-
"""我的认领：去掉和驳回原因重复的那半句"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
norm = raw.replace('\r\n', '\n')

old = '''                <div v-if="row.rejectReason && row.rejectReason.includes('物品丢失')" style="margin-top: 4px; color: #606266">
                  物品丢失不是你的责任；若站点找回并重新公开，你可以再次提交申请。
                </div>'''
new = '''                <div v-if="row.rejectReason && row.rejectReason.includes('物品丢失')" style="margin-top: 4px; color: #606266">
                  物品丢失不计入你的责任，也不影响诚信分。
                </div>'''
assert norm.count(old) == 1, norm.count(old)
norm = norm.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(norm.replace('\n', '\r\n') if crlf else norm)
print('OK ClaimListView')

# 数据侧：两条回填的原因同步精简（去掉与页面提示重复的后半句）
sql = '''UPDATE claim_apply
SET reject_reason = '物品丢失，本次认领终止：站点核查确认实物已被他人拿走。若物品找回并重新公开，你可以再次申请。'
WHERE item_id IN (SELECT id FROM found_item WHERE item_status = 8)
  AND apply_status = 2
  AND reject_reason LIKE '物品丢失%';
'''
io.open(r"D:\codex\codex-data\schoollose\demo-data\seed_lost_close2.sql", 'w', encoding='utf-8', newline='\n').write(sql)
print('SQL written')
