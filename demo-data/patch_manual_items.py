# -*- coding: utf-8 -*-
import io

P = r'D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java'
s = io.open(P, encoding='utf-8').read()

old = '''        if (manualPath) {
            handleReq.setRollbackItems(request.getRollbackItems() == null ? List.of() : request.getRollbackItems());
            handleReq.setItemDispose(StringUtils.hasText(request.getItemDispose())
                    ? request.getItemDispose() : dispute.getSiteDispose());
            actualItems = String.join(",", handleReq.getRollbackItems());'''

new = '''        if (manualPath) {
            List<String> itemsToUse = "ADJUST".equals(action)
                    ? (request.getRollbackItems() == null ? List.of() : request.getRollbackItems())
                    : siteSuggestItemsOf(dispute.getDisputeType(), dispute.getSiteVerdict());
            handleReq.setRollbackItems(itemsToUse);
            handleReq.setItemDispose(StringUtils.hasText(request.getItemDispose())
                    ? request.getItemDispose() : dispute.getSiteDispose());
            actualItems = String.join(",", itemsToUse);'''

assert old in s, 'manual path anchor missing'
s = s.replace(old, new, 1)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('manual path items fixed')
