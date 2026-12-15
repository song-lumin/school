# -*- coding: utf-8 -*-
"""管理工作台支持 ?tab=lost 直接落到丢失管理"""
import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')

old = """      if (row && row.status === 4) openDisputeCredit(row as any)
    }
  }
})
"""
assert t.count(old) == 1, t.count(old)
new = """      if (row && row.status === 4) openDisputeCredit(row as any)
    }
  } else if (route.query.tab === 'lost') {
    activeTab.value = 'lost'
    await loadLostItems()
  }
})
"""
t = t.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('tab=lost deep link')
