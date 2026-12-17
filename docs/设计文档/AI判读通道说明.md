# AI 判读通道说明（认领置信度）

> 一句话：**模型只出建议分，点位仍是唯一决策者。** 模型没就绪、超时、答非所问，一律自动退回规则算法，认领流程不会因为 AI 卡住。

## 1. 它在这条流程里的位置

```
失主提交答案 ──▶ ClaimConfidenceService（总入口）
                    │
                    ├─① 先算规则分（ClaimConfidenceAnalyzer，纯 Java，永远可用）
                    │
                    ├─② 有模型吗？provider 配好 + 有参考答案 + 答案非空 → 送模型
                    │      输入：物品标题 + 描述 + 点位问题 + 参考答案 + 失主答案
                    │      输出（严格 JSON）：{verdict, confidence, matched_points, conflict_points, reason}
                    │
                    ├─③ 融合：final = min(模型分, 规则分 + 15)
                    │      match → 80~100，partial → 50~79，mismatch → 0~39
                    │      规则认定「抄题面 / 冲突」时，模型最多给到 65
                    │
                    └─④ 任一步失败 → 纯规则分，理由后面补一句「（AI 未响应，按规则算法估分）」
点位看到的是：AI 判读 / 规则估分 标签 + 分数 + 一行理由，然后自己点通过或驳回。
```

## 2. 规则算法（A 档，永远兜底）

| 分项 | 权重 | 怎么算 |
| --- | --- | --- |
| 参考答案命中 | 50 | 完全相等 1.0；双向包含 0.85~0.9；字符重叠再分 0.75/0.5/0.25 |
| 与描述关联 | 20 | bigram 重合率；单字答案退化为「这个字是否出现在描述里」 |
| 信用分 | 15 | 信用高只做加成上限，不做扣分依据 |
| 历史表现 | 15 | 历史通过次数 vs 驳回次数 |

额外判定：
- 一个有效信息都没命中且不是「不知道/忘了/记不清」→ 判冲突，总分压到 ≤35、标低置信；
- 答案 ≥8 字且描述覆盖 ≥0.8 → 判「抄题面」，描述分 ×0.5；
- 低置信阈值 40 分，前端显示为橙色「偏低」。

## 3. 两条模型通道（换通道只改配置，不动代码）

| provider | 用途 | 关键配置 | 说明 |
| --- | --- | --- | --- |
| `ollama`（默认） | 本地小模型，零成本、不联网 | `OLLAMA_BASE_URL`、`OLLAMA_MODEL=qwen2.5:3b` | 走 `/api/chat`，`format=json`、`temperature=0` |
| `openai` | 任何 OpenAI 兼容云 API（智谱 GLM-4-Flash / 硅基流动 / DeepSeek / Moonshot / 本地 llama.cpp） | `AI_CONFIDENCE_PROVIDER=openai`、`AI_CONFIDENCE_BASE_URL`、`AI_CONFIDENCE_MODEL`、`AI_CONFIDENCE_API_KEY` | 走 `/chat/completions`，带 `response_format=json_object` |

公共开关（`application.yml` → `ai.confidence.*`）：

| 配置 | 默认 | 含义 |
| --- | --- | --- |
| `enabled` | false | 总开关，false 时一次网络请求都不发 |
| `timeout-ms` | 8000 | 超时即降级；云 API 建议 1500 |
| `double-check` | false | 同一输入跑两次，结论不一致 → 强制 partial + 标「两次判断不一致，已转人工」 |
| `cache-days` | 30 | 结果缓存在 Redis，key = SHA-256(model + 问题 + 参考答案 + 答案) 前 16 字节；同一道题同一个答案不重复花钱 |

## 4. 隐私与留痕

- 送模型前掩码：手机号 → `[手机号]`，学号/长数字 → `[学号]`；
- 只把最终**分数 + 一行理由 + 来源（AI/RULE）**写进 `claim_apply`（`confidence_score` / `confidence_reason` / `confidence_source`），不存模型原始输出；
- 模型判读不改变任何权限：通过/驳回仍然是点位负责人的按钮。

## 5. 怎么验证（三种方式，从便宜到贵）

### 5.1 用假模型验链路（不花算力，30 秒）

`demo-data/mock_llm_server.py` 是一个假的 OpenAI 兼容服务（只为验证请求格式 / 解析 / 融合 / 缓存）：

```powershell
# 1) 起假模型（返回固定 JSON，模拟 match / mismatch）
cd D:\codex\codex-data\schoollose\demo-data
python mock_llm_server.py

# 2) 起一个临时后端，把 provider 指到假模型
docker run -d --name school-backend-ai --network docker_school-network -p 8084:8080 `
  --add-host host.docker.internal:host-gateway `
  -e MYSQL_HOST=mysql -e MYSQL_PORT=3306 -e MYSQL_DATABASE=school_lost_found `
  -e MYSQL_USERNAME=root -e MYSQL_PASSWORD=root123456 `
  -e REDIS_HOST=redis -e REDIS_PORT=6379 -e REDIS_PASSWORD=redis123456 `
  -e AI_CONFIDENCE_ENABLED=true -e AI_CONFIDENCE_PROVIDER=openai `
  -e AI_CONFIDENCE_BASE_URL=http://host.docker.internal:8899 `
  -e AI_CONFIDENCE_MODEL=mock-llm -e AI_CONFIDENCE_API_KEY=mock `
  docker-backend

# 3) 跑五组答案对照
& .\demo-data\e2e-confidence-ai.ps1 -Base 'http://localhost:8084/api'

# 4) 收尾
docker rm -f school-backend-ai
```

已实测（假模型）：

| 用例 | 答案 | 分数 | 来源 | 说明 |
| --- | --- | --- | --- | --- |
| C1 正确短答 | 王 | 93 | AI | 模型 match 93，规则 94，取 min(93, 94+15) |
| C2 错误短答 | 李 | 39 | AI | 模型 mismatch，压到 0~39 段 |
| C3 抄题面 | 白色校园卡右上角浅绿色色块 | 39 | AI | 模型 mismatch + 规则判抄题面，双重压制 |
| C4 部分命中 | 签名栏写的是王 | 88 | AI | 模型 match 93，但规则只有 73 → 取 min(93, 88) |
| C5 含糊 | 不知道 | 39 | AI | 低置信，转人工核对 |

> C4 是这套设计的关键证据：**模型说对，也不让它越过规则的保守上限**（93 → 88）。

### 5.2 直接打宿主机模型（最快确认真模型可用，1 条命令）

```powershell
python demo-data\ollama_native_probe.py
```

五组答案各打一次，打印 `verdict / confidence / 耗时 / 理由`，不需要动后端。

### 5.3 走完整流程（要真分数用这个）

```powershell
& .\demo-data\e2e-confidence-ai.ps1 -Base 'http://localhost/api'
```

依次「清申请 → 提交答案 → 打印分数/低置信/来源/理由」，跑完自动清库，item6 保持公开、积分不变。

## 6. 当前环境状态（2026-12-15，已接通真模型）

**用宿主机上已装好的 Ollama，不折腾 Docker 镜像。** 本机 `D:\Ollama\ollama.exe` 自带两个模型：`qwen2.5:3b-instruct`（1.93 GB）、`qwen2.5:7b-instruct`（4.68 GB）。后端通过 `host.docker.internal:11434` 直连宿主机模型。

| 项 | 值 | 说明 |
| --- | --- | --- |
| provider | `ollama` | 本地零成本 |
| base-url | `http://host.docker.internal:11434` | compose 已加 `extra_hosts: host.docker.internal:host-gateway` |
| model | `qwen2.5:3b-instruct` | 注意标签带 `-instruct`，写成 `qwen2.5:3b` 会 404；同机还有 `qwen2.5:7b-instruct` 可切 |
| timeout | 25000 ms | 首次请求要把模型读进内存（实测 13 秒），之后 3–4 秒；请求带 `keep_alive=2h` 保持热态 |
| 宿主机前提 | `OLLAMA_HOST=0.0.0.0:11434` | Ollama 默认只听 127.0.0.1，容器连不上；已 `setx` 用户环境变量并重启 Ollama |

真模型实测（qwen2.5:3b-instruct，同一道题「卡背面签名栏写的姓氏」/ 参考答案「王」）：

| 用例 | 答案 | 分数 | 低置信 | 来源 | 模型给的理由 |
| --- | --- | --- | --- | --- | --- |
| C1 正确短答 | 王 | 100 | 否 | AI | 回答与参考答案一致｜命中：姓氏为王，与参考答案完全一致 |
| C2 错误短答 | 李 | 39 | 是 | AI | 姓氏不一致｜冲突：参考答案为「王」，失主回答为「李」 |
| C3 抄题面 | 白色校园卡右上角浅绿色色块 | 49 | 是 | AI | 复述题面但未回答签名姓氏 |
| C4 部分命中 | 签名栏写的是王 | 88 | 否 | AI | 回答与参考答案完全一致（规则只有 73，取保守分 88） |
| C5 含糊推脱 | 不知道 | 39 | 是 | AI | 失主回答表示不知道，与参考答案不一致 |

> 「低置信」现在有四个触发源：分数 < 40、模型判 mismatch、两次判读分歧、规则认定抄题面或事实冲突。

### 三个模型/开关的实测对比（同一道题、同一批五组答案）

| 配置 | 结论排序 | 单次耗时 | 说明 |
| --- | --- | --- | --- |
| **3b 单跑（当前默认）** | 95 / 39 / 49 / 88 / 39 | **3.8–5.9 秒（平均 4.4）** | 热态稳定，理由中文通顺，答辩演示首选 |
| 3b + 双跑校准 | 100 / 39 / 49 / 88 / 39 | 6.1–17.6 秒 | 五次都没出现分歧（temperature=0 比较稳），耗时翻倍但结论一致 |
| 7b 单跑 | 95 / 39 / 49 / 88 / 39 | 7–8.8 秒（首条 19 秒） | 判意见更干脆（「不知道」直接 mismatch 而不是 partial），分数与 3b 相同 |

> 逐条原始记录见 `demo-data/ai-compare.md` 与 `demo-data/ai-compare-raw.md`。

### 一键切换（答辩用）

```powershell
cd D:\codex\codex-data\schoollose
.\demo-data\switch-ai.ps1 -Profile 7b     # 3b / 7b / 3b-double / 7b-double / rule
.\demo-data\compare-ai.ps1 -Label '7b 演示'   # 五组答案重跑，自动留档
```

`switch-ai.ps1` 会做三件事：设好环境变量并重建后端、把**另一个模型卸载**（16G 内存同时驻留 3b+7b 会让首条判读慢到 32 秒）、预热当前模型（`keep_alive=2h`）。`rule` 档用于现场演示「关掉 AI 退回规则算法」的降级路径。

**当前采用：3b 单跑。** 分数排序和 7b 完全一致，速度快一半。

**冷启动问题已处理**：请求体里带 `keep_alive: "2h"`，模型判读后会在内存里留 2 小时（`GET :11434/api/ps` 可查 `expires_at`）。另外 `OllamaConfidenceClient` 复用了同一个 `HttpClient`，并在启动完成后异步预热一次（日志关键字「AI 预热完成」），所以后端重启后的第一条判读也从 15 秒降到 5.9 秒。

**Docker 版 ollama 镜像不用再拉了**：`ollama/ollama:latest`（约 1.5 GB）本机多次拉取失败（Docker Hub 直连 20 秒无数据；`docker.m.daocloud.io` / `docker.1ms.run` / `docker.xuanyuan.me` / `hub.rat.dev` 全部卡在 `Pulling fs layer`）。compose 里已改成 `profiles: ["ollama"]`，`docker compose up -d` 根本不会碰它；只有想跑「纯 Docker 内模型」时才需要 `docker compose --profile ollama up -d ollama`。

**安全提醒**：为了让容器能连，Ollama 现在监听 `0.0.0.0:11434`，同一局域网内其他设备也能访问这个模型端口（只消耗算力，不碰系统数据）。不想暴露时执行：

```powershell
[Environment]::SetEnvironmentVariable('OLLAMA_HOST',$null,'User')
Get-Process ollama | Stop-Process -Force
Start-Process "D:\Ollama\ollama.exe"
```

—— 但这样后端就连不上了，判读会自动退回规则算法。

## 7. 答辩口径（三句话）

1. 「规则算法负责兜底，模型负责细看语义，最终分数取两者保守值——AI 不会自己放行。」
2. 「任何模型故障都不影响认领：超时自动降级，理由里写清楚是规则估分。」
3. 「换模型只改环境变量：本地 Ollama 或任何免费云 API 都能接，代码零改动。」