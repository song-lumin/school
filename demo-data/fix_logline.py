# -*- coding: utf-8 -*-
import io

p = r"D:\codex\codex-data\schoollose\backend\src\main\java\com\school\lostfound\service\impl\ClaimServiceImpl.java"
raw = io.open(p, encoding="utf-8", newline="").read()
print("has_crlf", "\r\n" in raw)
lines = raw.splitlines(True)
out = []
dropped = 0
for i, ln in enumerate(lines):
    if "log.info(\"超期未取件释放" in ln:
        dropped += 1
        continue
    if dropped and ln.strip() == "}" and lines[i - 1].strip().startswith("log.info(\"超期未取件释放"):
        pass
    out.append(ln)
print("dropped", dropped)
io.open(p, "w", encoding="utf-8", newline="").write("".join(out))
