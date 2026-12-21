# -*- coding: utf-8 -*-
"""文档同步：staff 不提供个人认领/申诉入口"""
import io

p = r'D:\codex\codex-data\schoollose\docs\系统汇报-全流程说明.md'
s = io.open(p, encoding='utf-8').read()

old = '> 导航按角色收敛：普通用户看到「认领管理」「反馈中心」；站点与管理员账号这两项不进导航栏，只留「点位工作台 / 管理工作台」，需要以个人身份处理认领或申诉时，从头像下拉进入「我的认领」「反馈中心」。'
new = '> 导航按角色收敛：普通用户看到「认领管理」「反馈中心」；站点与管理员账号不提供个人认领 / 申诉入口——导航栏与头像下拉都没有这两项，只保留「点位工作台 / 管理工作台」和下拉里的「留档区」。管理员账号只做管理与核验，不参与个人认领、不发起申诉。'

assert old in s, 'anchor not found'
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('doc synced')
