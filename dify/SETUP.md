# Dify 本地部署：黄金交易工作流搭建手册

本目录包含可直接复制到 Dify 的 Code 节点脚本、Prompt 模板、JSON Schema 与 API 示例。

## 目录结构

```
dify/
├── SETUP.md                    # 本文件：逐步搭建说明
├── schemas/                    # 输入输出 JSON 规范
├── code-nodes/                 # Dify Code 节点 Python 脚本
├── prompts/                    # LLM / Vision Prompt 模板
└── api-examples/               # 测试数据与 API 调用示例
```

---

## 第 0 步：确认本地 Dify 环境

### 0.1 访问与版本

1. 浏览器打开本地 Dify，一般为 `http://localhost` 或 `http://<你的IP>:80`
2. 进入 **设置 → 关于**，记录版本号（建议 >= 0.15.x，Workflow 功能完整）
3. 确认以下容器/服务正常：
   - `api`：后端 API
   - `worker`：异步任务（Code 节点依赖）
   - `sandbox` 或 `ssrf_proxy`：Code 节点沙箱（**关键**）

### 0.2 模型供应商配置

进入 **设置 → 模型供应商**，至少配置：

| 用途 | 推荐模型 | 备注 |
|------|----------|------|
| 文本分析 | GPT-4o / Claude 3.5 Sonnet / 本地 Qwen2.5-72B | 数值分析 + 最终决策 |
| 视觉分析 | GPT-4o / Claude 3.5 Sonnet / Qwen-VL | **必须支持 Vision** |
| Embedding（可选） | text-embedding-3-small | 若后续加知识库 RAG |

**本地模型方案（Ollama）：**
- 在 Dify 中添加 Ollama 供应商，Base URL 填 `http://host.docker.internal:11434`（Docker 部署时）
- Vision 需用 `llava` 或 `qwen2-vl`，效果弱于 GPT-4o，建议先用云端 Vision 验证

### 0.3 Code 节点沙箱检查

Code 节点若报错 `sandbox not available`：

```bash
# 在 Dify docker-compose 目录检查
docker compose ps | grep sandbox
```

确保 `.env` 中：
- `CODE_EXECUTION_ENDPOINT` 已配置
- `CODE_EXECUTION_API_KEY` 与 sandbox 一致

**细节：** Code 节点只能使用 Python 标准库 + Dify 白名单库（`json`, `math`, `re` 等），不要用 `pandas`/`numpy`，本模块脚本已遵守此限制。

### 0.4 文件上传限制

进入 **设置 → 文件上传**（或环境变量）确认：
- 图片最大尺寸 >= 10MB
- 允许类型含 `png`, `jpg`, `jpeg`, `webp`
- 单次工作流 4 张图，建议每张 < 2MB

---

## 第 1 步：创建 Workflow 应用

1. 工作室 → **创建应用** → 选择 **工作流（Workflow）**
2. 名称：`黄金交易分析助手`
3. 图标/描述随意
4. **不要选 Chatflow**，必须用 Workflow 才能固定输入变量 + 结构化输出

---

## 第 2 步：配置 Start 节点（输入变量）

点击 **开始** 节点，添加以下变量：

| 变量名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `kline_json` | 文本 Text | 是 | - | 多周期 OHLCV JSON 字符串 |
| `position_json` | 文本 Text | 是 | - | 账户持仓 JSON 字符串 |
| `chart_15m` | 文件 File | 是 | - | 15 分钟 K 线截图 |
| `chart_1h` | 文件 File | 是 | - | 1 小时 K 线截图 |
| `chart_4h` | 文件 File | 是 | - | 4 小时 K 线截图 |
| `chart_1d` | 文件 File | 是 | - | 日线 K 线截图 |
| `risk_profile` | 下拉 Select | 否 | `balanced` | 选项：`conservative`, `balanced`, `aggressive` |
| `max_risk_pct` | 数字 Number | 否 | `2` | 单笔最大风险百分比 |

### 细节点

- `kline_json` / `position_json` 用 **Text** 而非 Paragraph，避免多余换行破坏 JSON
- 文件变量在后续 LLM 节点中通过 **视觉/文件变量引用** 传入
- `max_risk_pct` 在 Code 节点中会以 string 接收，脚本内已做 `float()` 转换

---

## 第 3 步：节点 1 — Code「数据校验与预处理」

1. 添加 **代码执行 Code** 节点，命名：`01_校验与预处理`
2. 语言：**Python3**
3. 输入变量映射：
   - `kline_json` ← Start / `kline_json`
4. 输出变量（在代码末尾定义）：
   - `validation_ok` (string)
   - `validation_errors` (string)
   - `preprocessed` (string)
5. 将 `code-nodes/01_validate_and_preprocess.py` **全文复制** 到代码框

### 连线

`Start` → `01_校验与预处理`

---

## 第 4 步：IF/ELSE「校验是否通过」

1. 添加 **条件分支 IF/ELSE**
2. 条件：`01_校验与预处理` / `validation_ok` **是** `true`
3. **True 分支** → 继续主流程
4. **False 分支** → 直接到 **结束** 节点，输出错误

### False 分支的 End 节点

添加 **结束 End** 节点（或 Answer），输出变量：
- `decision_json`：用 **模板** 节点拼接：

```json
{
  "error": true,
  "validation_errors": {{#01_校验与预处理.validation_errors#}}
}
```

---

## 第 5 步：节点 2 — LLM「数值面多周期分析」

1. 添加 **LLM** 节点，命名：`02_数值分析`
2. 模型：选你配置的强文本模型
3. 上下文：引用 `01_校验与预处理` / `preprocessed`
4. System Prompt：复制 `prompts/llm_numeric_analysis.txt`
5. 用户消息：可留空，或写「请分析」
6. **重要设置：**
   - 温度 `0.1`（降低随机性）
   - 开启 **JSON 模式**（若模型支持 Structured Output，直接粘贴 `schemas/output_decision.schema.json` 的子集）
   - 最大 Token >= 2048

### 变量引用写法

Prompt 中 `{{#preprocessed#}}` 在 Dify 里应改为：

```
{{#01_校验与预处理.preprocessed#}}
```

（具体节点名以你画布为准，下文均用「节点名.变量名」）

### 连线

`IF/ELSE (true)` → `02_数值分析`

---

## 第 6 步：节点 3~6 — Vision LLM「四周期图表分析」

为 **15m / 1h / 4h / 1d** 各建一个 LLM 节点，结构相同：

| 节点名 | 图片输入 | timeframe 常量 |
|--------|----------|----------------|
| `03_Vision_15m` | Start / `chart_15m` | 15m |
| `04_Vision_1h` | Start / `chart_1h` | 1h |
| `05_Vision_4h` | Start / `chart_4h` | 4h |
| `06_Vision_1d` | Start / `chart_1d` | 1d |

### 每个 Vision 节点配置

1. 模型：**必须选 Vision 模型**（GPT-4o、Claude 3.5 Sonnet 等）
2. System Prompt：复制 `prompts/llm_vision_chart.txt`，把 `{{timeframe}}` 替换为对应周期
3. **添加视觉变量**：在 LLM 节点的「视觉」区域，添加对应 `chart_*` 文件变量
4. 温度 `0.1`
5. 输出变量名默认为 `text`

### 细节点

- 截图务必包含 **成交量副图**，与 Prompt 要求一致
- 四个 Vision 节点可 **并行** 连接在 `02_数值分析` 之后（Dify 支持并行分支）
- 若 Vision 模型较弱，可在 Prompt 末尾加：`如果无法判断，direction 填 NEUTRAL，confidence 不超过 0.4`

### 连线

```
IF/ELSE(true) → 02_数值分析
IF/ELSE(true) → 03_Vision_15m  （并行）
IF/ELSE(true) → 04_Vision_1h   （并行）
IF/ELSE(true) → 05_Vision_4h   （并行）
IF/ELSE(true) → 06_Vision_1d   （并行）
```

---

## 第 7 步：节点 7 — Code「多周期共振评分」

1. 添加 Code 节点：`07_共振评分`
2. 输入变量：

| 变量 | 来源 |
|------|------|
| `preprocessed` | `01_校验与预处理.preprocessed` |
| `numeric_analysis` | `02_数值分析.text` |
| `vision_15m` | `03_Vision_15m.text` |
| `vision_1h` | `04_Vision_1h.text` |
| `vision_4h` | `05_Vision_4h.text` |
| `vision_1d` | `06_Vision_1d.text` |

3. 输出变量：`confluence` (string)
4. 复制 `code-nodes/02_confluence_score.py`

### 细节点

- 此节点必须等 **02 + 03~06 全部完成** 后再执行
- 在 Dify 中使用 **变量聚合器 Variable Aggregator** 或在画布上将多路汇入此节点

### 推荐：使用 Variable Aggregator

1. 添加 **变量聚合器**
2. 将 `02_数值分析.text` 与四个 Vision 的 `text` 聚合
3. 再连到 `07_共振评分`

---

## 第 8 步：节点 8 — Code「持仓风控闸门」

1. Code 节点：`08_风控闸门`
2. 输入：

| 变量 | 来源 |
|------|------|
| `position_json` | Start / `position_json` |
| `confluence` | `07_共振评分.confluence` |
| `max_risk_pct` | Start / `max_risk_pct` |
| `risk_profile` | Start / `risk_profile` |

3. 输出：
   - `risk_gate_passed` (string)
   - `risk_context` (string)
   - `suggested_lots` (string)

4. 复制 `code-nodes/03_risk_gate.py`

---

## 第 9 步：节点 9 — LLM「最终决策」

1. LLM 节点：`09_最终决策`
2. 模型：强文本模型
3. Prompt：复制 `prompts/llm_final_decision.txt`，替换变量引用：

```
{{#07_共振评分.confluence#}}
{{#08_风控闸门.risk_context#}}
{{#sys.query#}}  → 改为 Start.position_json
{{#01_校验与预处理.preprocessed#}}
```

4. 温度 `0.1`
5. 开启 JSON 模式

### 连线

`08_风控闸门` → `09_最终决策`

---

## 第 10 步：节点 10 — Code「合并输出兜底」

1. Code 节点：`10_合并输出`
2. 输入：

| 变量 | 来源 |
|------|------|
| `final_llm_text` | `09_最终决策.text` |
| `risk_context` | `08_风控闸门.risk_context` |
| `confluence` | `07_共振评分.confluence` |
| `suggested_lots` | `08_风控闸门.suggested_lots` |
| `preprocessed` | `01_校验与预处理.preprocessed` |

3. 输出：`decision_json` (string)
4. 复制 `code-nodes/04_merge_output.py`

---

## 第 11 步：End 节点

1. 添加 **结束 End**
2. 输出变量：

| 输出名 | 类型 | 值 |
|--------|------|-----|
| `decision_json` | String | `{{#10_合并输出.decision_json#}}` |
| `summary` | String | 可用模板从 JSON 中提取，或直接再开一个 LLM 生成人话摘要 |

3. 发布应用：**右上角发布**

---

## 第 12 步：完整节点拓扑图

```
[Start]
   │
   ▼
[01_校验与预处理]
   │
   ▼
[IF validation_ok == true]
   ├─ false ──► [End 错误输出]
   │
   └─ true ──┬──► [02_数值分析] ────────────────┐
             ├──► [03_Vision_15m] ─────────────┤
             ├──► [04_Vision_1h]  ─────────────┤
             ├──► [05_Vision_4h]  ─────────────┼──► [07_共振评分]
             └──► [06_Vision_1d]  ─────────────┘
                                              │
                                              ▼
                                        [08_风控闸门]
                                              │
                                              ▼
                                        [09_最终决策]
                                              │
                                              ▼
                                        [10_合并输出]
                                              │
                                              ▼
                                           [End]
```

---

## 第 13 步：控制台手动测试

### 13.1 准备测试数据

- K 线：复制 `api-examples/sample_kline.json` 全部内容到 `kline_json`
- 持仓：复制 `api-examples/sample_position.json` 到 `position_json`
- 截图：从 TradingView 导出 XAUUSD 四周期图（含成交量）

### 13.2 运行

1. 应用 → **运行** → 工作流
2. 填入各字段，上传 4 张图
3. 查看 `decision_json` 输出

### 13.3 验收清单

- [ ] `validation_ok=false` 时，错误 K 线能正确拦截
- [ ] 四周期趋势判断合理
- [ ] 有持仓时 `recommended_action` 不是简单 OPEN
- [ ] `confidence < 0.6` 时建议 WAIT
- [ ] 输出为合法 JSON，可被 `json.loads()` 解析

---

## 第 14 步：API 调用（供后续自动化）

### 14.1 获取 API Key

应用 → **访问 API** → 创建 API 密钥

### 14.2 上传图片

```bash
curl -X POST "http://localhost/v1/files/upload" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -F "file=@/path/to/xau_15m.png" \
  -F "user=gold-trader-001"
```

返回 `{"id": "file-uuid-..."}`

### 14.3 运行工作流

```bash
curl -X POST "http://localhost/v1/workflows/run" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -H "Content-Type: application/json" \
  -d '{
    "inputs": {
      "kline_json": "...",
      "position_json": "...",
      "chart_15m": {"type":"image","transfer_method":"local_file","upload_file_id":"file-id-15m"},
      "chart_1h": {"type":"image","transfer_method":"local_file","upload_file_id":"file-id-1h"},
      "chart_4h": {"type":"image","transfer_method":"local_file","upload_file_id":"file-id-4h"},
      "chart_1d": {"type":"image","transfer_method":"local_file","upload_file_id":"file-id-1d"},
      "risk_profile": "balanced",
      "max_risk_pct": 2
    },
    "response_mode": "blocking",
    "user": "gold-trader-001"
  }'
```

### 14.4 响应结构

```json
{
  "data": {
    "outputs": {
      "decision_json": "{...}"
    },
    "status": "succeeded"
  }
}
```

完整 Python 示例见 `api-examples/run_workflow.py`。

---

## 第 15 步：关键细节与踩坑

### 15.1 JSON 被 LLM 包在 Markdown 里

- 已在 Code 节点 02、04 中用正则提取 ` ```json ... ``` `
- 最终决策 LLM 的 Prompt 已强调「不要 Markdown」
- 若仍不稳定，在 LLM 节点开启 **JSON Schema 强制输出**

### 15.2 图片与 K 线时间不一致

- `kline_json.timestamp` 应与截图拍摄时间差 < 1 根 K 线
- 在 `01_校验与预处理` 可扩展：对比最后一根 K 线时间与当前时间

### 15.3 并行 Vision 节点超时

- 本地 Vision 模型慢时，将 `response_mode` 改为 `streaming`
- 或四个 Vision 合并为一个 LLM 节点（一次传 4 张图），但分析质量可能下降

### 15.4 Docker 内访问本机 Ollama

- Base URL 用 `http://host.docker.internal:11434`，不要用 `localhost`

### 15.5 worker 内存

- 单次工作流：1 次文本 LLM + 4 次 Vision + 3 次 Code
- 建议 worker 容器内存 >= 4GB

### 15.6 中文输出乱码

- Code 节点用 `ensure_ascii=False`（脚本已处理）
- API 调用 Content-Type 带 `charset=utf-8`

### 15.7 风控参数调优

在 `03_risk_gate.py` 中可调整：
- `MIN_CONFIDENCE = 0.60`
- `MAX_TOTAL_EXPOSURE_LOTS = 2.0`
- `PROFILE_MULTIPLIER` 保守/激进系数

---

## 第 16 步（可选）：知识库增强

1. 创建知识库 `黄金交易系统`
2. 上传你的交易规则 PDF/MD（入场规则、禁交易时段等）
3. 在 `09_最终决策` 前加 **知识检索** 节点
4. 将检索结果注入最终 LLM Prompt

---

## 第 17 步（可选）：日志与审计

1. 在工作流末尾加 **HTTP 请求** 节点
2. POST `decision_json` 到你自己的日志服务
3. 字段：`timestamp`, `inputs_hash`, `decision`, `confidence`

---

## 下一步

本模块完成后，可接入：
1. TradingView Webhook → 中间服务 → 本工作流 API
2. MT5 持仓同步 → `position_json`
3. 定时截图服务 → 四张 `chart_*`

这些属于「数据接入层」，在 Dify 模块验证通过后再做。
