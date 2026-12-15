# -*- coding: utf-8 -*-
"""精简认领管理操作列提示，压缩行高"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\ClaimListView.vue'
s = io.open(p, encoding='utf-8').read()

old = """                已领取成功。自领取日起 7 天内为保障期：如有物品不符、调监控核对等需求可申诉；
                <span v-if="warrantyDeadline(row)">保障截止 {{ warrantyDeadline(row) }}，逾期将无法再申请调取监控或系统申诉。</span>
                <div style="margin-top: 4px; color: #e6a23c">
                  若已领取后发现不是自己的物品：请在保障期内到「反馈中心」发起「物品不符」申诉；申诉通过后物品转为「待归还」，
                  请将实物送回原投放点，站点确认「归还入库」后物品重新公开，真正的失主才能继续认领。
                </div>"""
new = """                已领取成功<span v-if="warrantyDeadline(row)"> · 保障期至 {{ warrantyDeadline(row) }}</span>
                <div style="margin-top: 4px; color: #e6a23c">
                  不是自己的？保障期内到「反馈中心」发起「物品不符」申诉，通过后送回站点即重新公开。
                </div>"""

assert old in s, 'claim hint block not found'
s = s.replace(old, new, 1)
s = s.replace('<el-table-column label="操作" width="280" fixed="right">',
              '<el-table-column label="操作" width="320" fixed="right">', 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('claim hint trimmed')
