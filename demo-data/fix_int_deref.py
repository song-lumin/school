import io
p=r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\DropPointServiceImpl.java"
s=io.open(p,"r",encoding="utf-8",newline="").read()
old="if (!ItemStatus.LOST.getCode().equals(item.getItemStatus())) {"
new="if (item.getItemStatus() == null || item.getItemStatus() != ItemStatus.LOST.getCode()) {"
assert s.count(old)==1
io.open(p,"w",encoding="utf-8",newline="").write(s.replace(old,new))
print("OK")
