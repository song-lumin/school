import io

p = r"D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.count('<el-table-column label="状态" width="196">')
b = s.count('<el-table-column label="操作" width="196">')
s = s.replace('<el-table-column label="状态" width="196">', '<el-table-column label="状态" width="180">')
s = s.replace('<el-table-column label="操作" width="196">', '<el-table-column label="操作" width="188">')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("status", a, "op", b)
