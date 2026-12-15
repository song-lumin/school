# -*- coding: utf-8 -*-
"""汇报文档补一句导航按角色收敛"""
import io

p = r'D:\codex\codex-data\schoollose\docs\系统汇报-全流程说明.md'
s = io.open(p, encoding='utf-8').read()

anchor = '> 系统管理员自动拥有全部站点权限。进 `/point-admin` 时会提示「本页只显示点位负责人自己点位的工单」，避免误以为工单丢了。'
add = anchor + '''

> 导航按角色收敛：普通用户看到「认领管理」「反馈中心」；站点与管理员账号这两项不进导航栏，只留「点位工作台 / 管理工作台」，需要以个人身份处理认领或申诉时，从头像下拉进入「我的认领」「反馈中心」。'''

assert anchor in s, 'anchor not found'
s = s.replace(anchor, add, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('doc updated')
