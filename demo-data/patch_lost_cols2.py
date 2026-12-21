import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
s = io.open(p, encoding="utf-8", newline="").read()
n = s.count('label="操作" width="196" fixed="right"')
s = s.replace('label="操作" width="196" fixed="right"', 'label="操作" width="188" fixed="right"')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("op-fixed", n)
