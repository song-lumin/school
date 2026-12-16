import json
from http.server import BaseHTTPRequestHandler, HTTPServer

# 假模型：模拟「回答与参考答案一致」时返回 match，答案明显不同则 mismatch
# 只用于验证后端 AI 通道链路（请求格式 / 解析 / 融合 / 缓存），不是真模型
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        raw = self.rfile.read(length).decode('utf-8', 'ignore')
        body = json.loads(raw or '{}')
        user_msg = ''
        for m in body.get('messages', []):
            if m.get('role') == 'user':
                user_msg = m.get('content', '')
        ref = ''
        ans = ''
        for line in user_msg.splitlines():
            if line.startswith('参考答案：'):
                ref = line[len('参考答案：'):].strip()
            if line.startswith('失主回答：'):
                ans = line[len('失主回答：'):].strip()
        if ref and ans and (ref in ans or ans in ref or ref[0] == ans[0]):
            verdict = {"verdict": "match", "confidence": 93,
                       "matched_points": ["回答与参考答案指向同一事实"],
                       "conflict_points": [], "reason": "mock 判读：一致"}
        else:
            verdict = {"verdict": "mismatch", "confidence": 90,
                       "matched_points": [],
                       "conflict_points": ["参考答案与回答不一致"],
                       "reason": "mock 判读：不一致"}
        payload = {
            "id": "mock-1",
            "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant",
                                                "content": json.dumps(verdict, ensure_ascii=False)},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}
        }
        data = json.dumps(payload).encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print("mock-hit", self.path)


if __name__ == '__main__':
    HTTPServer(('0.0.0.0', 8899), Handler).serve_forever()