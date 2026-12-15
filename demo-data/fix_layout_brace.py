# -*- coding: utf-8 -*-
"""修复 handleCommand 缺失的闭合括号"""
import io

p = r'D:\codex\codex-data\schoollose\frontend\src\views\LayoutView.vue'
s = io.open(p, encoding='utf-8').read()

old = """  } else if (command === 'archive') {
    router.push('/archive')

}
</script>"""
new = """  } else if (command === 'archive') {
    router.push('/archive')
  }
}
</script>"""

assert old in s, 'broken tail not found'
s = s.replace(old, new, 1)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('fixed braces')
