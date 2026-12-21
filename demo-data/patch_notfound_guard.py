# -*- coding: utf-8 -*-
"""物品已取件/归档后，不允许再被判「丢失」或「未投放」"""
import io
import sys

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DisputeServiceImpl.java"
raw = io.open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
text = raw.replace("\r\n", "\n")
old = """        dispute.setHandleResult(outcome);
"""
new = """        dispute.setHandleResult(outcome);

        // 已经取件/归档/作废的实物，不可能再「被他人拿走」或「从未投放」：
        // 这条拦住站点把已交付的物品改回「丢失待查」，否则失主手里的东西在系统里又丢了。
        boolean itemClosed = item.getItemStatus() != null
                && (item.getItemStatus().equals(ItemStatus.PICKED_UP.getCode())
                || item.getItemStatus().equals(ItemStatus.ARCHIVED.getCode())
                || item.getItemStatus().equals(ItemStatus.VOIDED.getCode()));
        if (itemClosed && !RESULT_FOUND.equals(outcome)) {
            throw new BusinessException(409, "这件已经取件/归档，不能再判「丢失」或「未投放」；如确有争议请走损坏或其他核查");
        }
"""
if text.count(old) != 1:
    print("FAIL count", text.count(old))
    sys.exit(1)
text = text.replace(old, new)
io.open(p, "w", encoding="utf-8", newline="").write(text.replace("\n", "\r\n") if crlf else text)
print("OK guard")
