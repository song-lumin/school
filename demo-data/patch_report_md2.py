# -*- coding: utf-8 -*-
"""把反馈中心整页与「沟通」入口写进阶段五"""
import io

p = r'D:\codex\codex-data\schoollose\docs\系统汇报-全流程说明.md'
s = io.open(p, encoding='utf-8').read()

anchor = '![我的纠纷申诉](系统汇报截图/09-user-my-disputes.png)'
add = '''![反馈中心](系统汇报截图/36-feedback.png)

反馈中心是用户侧的全部事后通道，四个页签分工明确：

- **我的举报**：举报别人的帖子（描述不符、虚假投放）。
- **我的纠纷申诉**：领取后物品不符 / 损坏 / 被冒领 / 其他。
- **被下架申诉**：帖子被下架后的复议入口。
- **联系我们**：一般问题。

页签上方那行小字是分流规则：**现场找不到实物，不要提纠纷，去「我的认领」点「找不到物品，报站点核查」**——两条路走的是不同工单，走错了要退回重提。每张工单右侧有「沟通」按钮，可以在工单内直接与站点、管理员留言。

''' + anchor

assert anchor in s
s = s.replace(anchor, add, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('injected feedback block')
