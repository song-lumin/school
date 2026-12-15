# -*- coding: utf-8 -*-
import io

ADMIN = r'D:\codex\codex-data\schoollose\frontend\src\views\AdminView.vue'
DISPUTE = r'D:\codex\codex-data\schoollose\frontend\src\views\DisputeView.vue'


def patch(path, old, new):
    with io.open(path, encoding='utf-8') as f:
        s = f.read()
    assert s.count(old) == 1, (path, s.count(old))
    s = s.replace(old, new)
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    print('patched', path)


patch(ADMIN,
      """              :preview-src-list="handling.evidenceImages"
              fit="cover"
              style="width: 70px; height: 70px; margin-right: 6px"
            />""",
      """              :preview-src-list="handling.evidenceImages"
              fit="cover"
              style="width: 70px; height: 70px; margin-right: 6px; cursor: zoom-in"
              preview-teleported
            />""")

patch(DISPUTE,
      """              :preview-src-list="current.evidenceImages"
              fit="cover"
              style="width: 80px; height: 80px; margin-right: 8px"
            />""",
      """              :preview-src-list="current.evidenceImages"
              fit="cover"
              style="width: 80px; height: 80px; margin-right: 8px; cursor: zoom-in"
              preview-teleported
            />""")
