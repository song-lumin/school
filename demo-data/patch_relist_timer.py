# -*- coding: utf-8 -*-
"""放回后重新计时，避免老物品刚公开就被判超期"""
import io

P = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java'
s = io.open(P, encoding='utf-8').read()

old = '''        } else {
            updateWrapper.set(FoundItem::getClaimedAt, null);
        }'''
new = '''        } else {
            updateWrapper.set(FoundItem::getClaimedAt, null)
                    // 重新公开即重新计时：不重置的话，发布已超 7 天的易腐件放回后会被当晚的超期任务直接归档
                    .set(FoundItem::getPublishedAt, LocalDateTime.now())
                    .set(FoundItem::getExpireWarningSent, 0);
        }'''
assert old in s, 'anchor missing'
s = s.replace(old, new, 1)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('OK relist timer reset')
