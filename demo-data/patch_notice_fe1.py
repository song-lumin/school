# -*- coding: utf-8 -*-
"""前端：公开列表只看进行中；被下架可修改重提"""
import io

BASE = r"D:\codex\codex-data\schoollose\frontend\src"


def patch(path, pairs):
    raw = io.open(path, encoding='utf-8', newline='').read()
    crlf = '\r\n' in raw
    t = raw.replace('\r\n', '\n')
    for old, new in pairs:
        assert t.count(old) == 1, (path, old[:60])
        t = t.replace(old, new)
    io.open(path, 'w', encoding='utf-8', newline='').write(t.replace('\n', '\r\n') if crlf else t)
    print('patched', path.split('\\')[-1])


# 1 api：新增 updateNotice
patch(BASE + r"\api\index.ts", [
    ("""  getById(id: number | string) {
    return request.get<any, ApiResponse<LostNotice>>(`/lost-notices/${id}`)
  },""",
     """  getById(id: number | string) {
    return request.get<any, ApiResponse<LostNotice>>(`/lost-notices/${id}`)
  },

  /** 修改启事；若原为已下架，提交即重新公开 */
  updateNotice(id: number | string, data: LostNoticeRequest) {
    return request.put<any, ApiResponse<LostNotice>>(`/lost-notices/${id}`, data)
  },"""),
])

# 2 列表：只查进行中
patch(BASE + r"\views\LostNoticeListView.vue", [
    ("""    const res = await lostNoticeApi.list({
      keyword: queryForm.keyword || undefined,
      category: queryForm.category || undefined,
      page: queryForm.page,
      size: queryForm.size
    })""",
     """    const res = await lostNoticeApi.list({
      keyword: queryForm.keyword || undefined,
      category: queryForm.category || undefined,
      status: 0,
      page: queryForm.page,
      size: queryForm.size
    })"""),
])

# 3 状态枚举：只保留进行中 / 已下架
patch(BASE + r"\types\index.ts", [
    ("""  0: { text: '进行中', type: 'success' },
  1: { text: '已找到', type: 'primary' },
  2: { text: '已关闭', type: 'info' },
  3: { text: '已下架', type: 'danger' }""",
     """  0: { text: '进行中', type: 'success' },
  3: { text: '已下架', type: 'danger' }"""),
])
