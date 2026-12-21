import json
import time
import urllib.request

SYSTEM = """你是校园失物招领系统的核验助手。你的唯一任务：判断「失主的回答」是否指向「点位登记的参考答案」。
严格规则：
1. 只依据给定信息判断，不得猜测。
2. 参考答案可能是很短的一个词。
3. 同一事实（同义、缩写、包含关系、笔误）判 match；只对上一部分判 partial；明显不同或推脱判 mismatch。
6. 只输出 JSON：{"verdict":"match|partial|mismatch","confidence":0-100,"matched_points":["..."],"conflict_points":["..."],"reason":"一句话"}"""

CASES = [
    ("王", "王"),
    ("王", "李"),
    ("王", "白色校园卡右上角浅绿色色块"),
    ("王", "签名栏写的是王"),
    ("王", "不知道"),
]

for model in ["qwen2.5:7b-instruct"]:
    for ref, ans in CASES:
        user = f"物品标题：校园卡\n物品描述：白色校园卡，右上角有浅绿色色块\n防伪问题：卡背面签名栏写的姓氏是什么？\n参考答案：{ref}\n失主回答：{ans}\n请只输出 JSON。"
        body = {
            "model": model,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_predict": 220},
        }
        req = urllib.request.Request("http://127.0.0.1:11434/api/chat",
                                     data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        t0 = time.time()
        try:
            raw = urllib.request.urlopen(req, timeout=120).read().decode("utf-8")
            cost = time.time() - t0
            content = json.loads(raw)["message"]["content"]
            v = json.loads(content)
            print(f"[{model}] ans={ans!r} -> {v.get('verdict')} conf={v.get('confidence')} {cost:.1f}s | {v.get('reason')}")
        except Exception as e:
            print(f"[{model}] ans={ans!r} -> FAIL {e} ({time.time()-t0:.1f}s)")