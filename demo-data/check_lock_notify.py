# -*- coding: utf-8 -*-
import io

p = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java'
s = io.open(p, encoding='utf-8').read()

# 现场取消：作废排队锁后是否逐条推送
i = s.find('List<ClaimApply> voidedApplies')
print('=== cancelPickup 作废后处理 ===')
print(s[i:i + 1500])

# 取件成功：其余锁定单处理
j = s.find('此前被锁定的其余认领回复统一标记为2认领驳回')
print('\n=== pickup 作废其余锁定 ===')
print(s[j:j + 1600])
