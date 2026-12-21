import json
import urllib.request

body = {
    "model": "mock",
    "messages": [
        {"role": "user", "content": "物品标题：校园卡\n参考答案：王\n失主回答：王\n请只输出 JSON。"}
    ],
}
req = urllib.request.Request("http://localhost:8899/chat/completions",
                             data=json.dumps(body).encode("utf-8"),
                             headers={"Content-Type": "application/json"})
print(urllib.request.urlopen(req, timeout=5).read().decode("utf-8"))