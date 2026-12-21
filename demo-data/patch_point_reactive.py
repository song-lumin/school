# -*- coding: utf-8 -*-
import io
p = r"D:\codex\codex-data\schoollose\frontend\src\views\PointAdminView.vue"
raw = io.open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
old = "import { ref, computed, onMounted, watch } from 'vue'"
assert t.count(old) == 1
t = t.replace(old, "import { ref, reactive, computed, onMounted, watch } from 'vue'")
io.open(p, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
print('reactive imported')
