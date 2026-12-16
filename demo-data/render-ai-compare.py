# -*- coding: utf-8 -*-
"""Append one comparison section (Chinese, UTF-8) to demo-data/ai-compare-raw.md from a JSON log.

Used by compare-ai.ps1: PowerShell passes the json path, this script does all the
Chinese text so we never rely on the console code page.
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "ai-compare-raw.md"


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: render-ai-compare.py <json-file>")
        return 2
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    rows = data["rows"]
    secs = [r["secs"] for r in rows if isinstance(r.get("secs"), (int, float))]
    avg = round(sum(secs) / len(secs), 1) if secs else 0

    lines = []
    lines.append(f"### {data['label']}")
    lines.append("")
    lines.append(
        f"- 模型 `{data['model']}` / 双跑 `{data['doubleCheck']}` / 开关 `{data['enabled']}`"
        f" / 平均 {avg} 秒 / 时间 {data['ts']}"
    )
    lines.append("")
    lines.append("| 用例 | 分数 | 低置信 | 来源 | 耗时 | 理由 |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for r in rows:
        reason = str(r.get("reason") or "").replace("|", "/")
        lines.append(
            f"| {r['case']} | {r['score']} | {r['low']} | {r['source']} | {r['secs']}s | {reason} |"
        )
    lines.append("")

    if not out.exists():
        out.write_text("# AI 判读：逐次运行记录\n\n", encoding="utf-8")
    with out.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"appended to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())