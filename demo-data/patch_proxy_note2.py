import io
p=r"D:\codex\codex-data\schoollose\frontend\src\views\ItemDetailView.vue"
s=io.open(p,"r",encoding="utf-8",newline="").read()
old="管理员代审：点「同意」会先给发布人和站点各发一条提醒；代审单取件后不发认领积分（拾获 +3 照发）。"
new="管理员代审：点「代为同意」会先给发布人和站点各发一条提醒；代审单取件后不发认领积分（拾获 +3 照发）。催不动就先点「提醒发布人审核」。"
assert s.count(old)==1, s.count(old)
s=s.replace(old,new)
io.open(p,"w",encoding="utf-8",newline="").write(s)
print("OK")
