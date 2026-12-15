# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\设计说明-纠纷两段处置与积分执行.md'
s = io.open(p, encoding='utf-8').read()

s = s.replace('| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | 待归还（收回后作废归档） | 认领方认领分 | — | 否 |',
              '| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | **作废归档 VOIDED**（实物线下收回，不再公开） | 认领方认领分 | — | 否 |', 1)

s = s.replace('1. 损坏件一律 `RETURNING → 作废/归档`，**绝不回公开池**。',
              '1. 损坏件结论即置 `VOIDED`，线下收回后直接归档，**任何路径都不回公开池**。', 1)

s = s.replace('3. **损坏件不再回公开池，但保留发布人奖励**',
              '3. **损坏件不再回公开池（结论即 VOIDED），但保留发布人奖励**', 1)

assert '**作废归档 VOIDED**' in s
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('doc updated')
