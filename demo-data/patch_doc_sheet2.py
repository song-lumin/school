# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\设计说明-纠纷两段处置与积分执行.md'
s = io.open(p, encoding='utf-8').read()

s = s.replace('| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | **作废归档 VOIDED**（实物线下收回，不再公开） | 认领方认领分 | — | 否 |',
              '| 物品损坏 | `DAMAGE_CLAIMER` 认领人责任 | 待归还（站点收回后作废归档） | 认领方认领分 | — | 否 |', 1)
s = s.replace('| 找不到物品 | `NF_NOT_DELIVERED` 从未投放 | **作废 VOIDED** | 招领方投放分、转发分 | **扣发布人 2 分** | 否 |',
              '| 找不到物品 | `NF_NOT_DELIVERED` 从未投放 | **作废 VOIDED** | **招领方投放分 +1**（+3 与转发分未成交、从未发放） | **扣发布人 2 分** | 否 |', 1)
s = s.replace('1. 损坏件结论即置 `VOIDED`，线下收回后直接归档，**任何路径都不回公开池**。',
              '1. 损坏件结论落 `RETURNING`（等站点把实物收回来），**入库那一步按结算类型强制作废**，任何路径都不回公开池。', 1)

io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('doc aligned:', s.count('站点收回后作废归档'), s.count('招领方投放分 +1'))
