# -*- coding: utf-8 -*-
"""管理员下架只针对进行中的公开启事"""
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\controller\ModerationController.java"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """        LostNotice notice = lostNoticeMapper.selectById(id);
        if (notice == null) throw new BusinessException(404, "启事不存在");
        notice.setStatus(3);"""
new = """        LostNotice notice = lostNoticeMapper.selectById(id);
        if (notice == null) throw new BusinessException(404, "启事不存在");
        // 只处理公开列表里的启事；已下架的无需重复处理
        if (notice.getStatus() == null || notice.getStatus() != 0) {
            throw new BusinessException(409, "这条启事已不在公开列表，无需下架");
        }
        notice.setStatus(3);"""
assert t.count(old) == 1
t = t.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('ok')
