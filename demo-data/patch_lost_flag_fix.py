# -*- coding: utf-8 -*-
"""修正：确认丢失时清掉「已找回」标记，避免物品同时是找回和丢失"""
import io

p = (r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound"
     r"\service\impl\DisputeServiceImpl.java")
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """            item.setItemStatus(ItemStatus.LOST.getCode());
            if (item.getLostAt() == null) {
                // 进丢失管理的起点；结案会再走一遍本分支，不能把时间往后推
                item.setLostAt(LocalDateTime.now());
            }
            foundItemMapper.updateById(item);
"""
new = """            if (item.getLostAt() == null) {
                // 进丢失管理的起点；结案会再走一遍本分支，不能把时间往后推
                item.setLostAt(LocalDateTime.now());
            }
            // 最终结论是「找不回来」：之前若有「已找回」标记必须清掉，否则一件东西会同时是找回和丢失
            foundItemMapper.update(null, new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                    .eq(FoundItem::getId, item.getId())
                    .set(FoundItem::getItemStatus, ItemStatus.LOST.getCode())
                    .set(FoundItem::getLostAt, item.getLostAt())
                    .set(FoundItem::getLostRecoveredAt, null)
                    .set(FoundItem::getClaimedAt, null));
"""
assert t.count(old) == 1
t = t.replace(old, new)

old2 = """        item.setItemStatus(ItemStatus.LOST.getCode());
        if (item.getLostAt() == null) {
            item.setLostAt(LocalDateTime.now());
        }
        item.setClaimedAt(null);
        foundItemMapper.updateById(item);
"""
new2 = """        if (item.getLostAt() == null) {
            item.setLostAt(LocalDateTime.now());
        }
        foundItemMapper.update(null, new com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper<FoundItem>()
                .eq(FoundItem::getId, item.getId())
                .set(FoundItem::getItemStatus, ItemStatus.LOST.getCode())
                .set(FoundItem::getLostAt, item.getLostAt())
                .set(FoundItem::getLostRecoveredAt, null)
                .set(FoundItem::getClaimedAt, null));
"""
assert t.count(old2) == 1
t = t.replace(old2, new2)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('OK')
