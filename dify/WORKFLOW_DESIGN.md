# 黄金交易工作流 — 设计流程与细节点

本文是 Dify Workflow 的**设计说明书**：说明为什么这样拆节点、数据如何流转、每个节点的职责与配置要点。

相关文档：
- [WORKFLOW_INPUTS.md](WORKFLOW_INPUTS.md) — 输入参数与脚本
- [SETUP.md](SETUP.md) — 画布逐步搭建
- [BACKEND_INTEGRATION.md](BACKEND_INTEGRATION.md) — 后端 API 传图

---

## 一、设计目标

| 目标 | 做法 |
|------|------|
| 多周期共振分析 | K 线数值（15m/1h/4h/1d）+ 4 张 TV 截图 Vision |
| 结合持仓给建议 | 风控 Code 节点读取 `position_json` |
| 输出可程序化 | 结构化 `decision_json`，非自然语言废话 |
| 风险可控 | Code 硬规则闸门 + LLM 软判断 |
| 本地可部署 | 图片 `local_file` 上传，不依赖公网 URL |
| Phase 1 不下单 | 输出方向/价位/操作建议，不连券商 API |

---

## 二、整体架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         输入层（Start）                          │
│  kline_json │ position_json │ chart_images[4] │ risk_*           │
└───────────────────────────────┬─────────────────────────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  确定性层（Code）                                                  │
│  01 校验预处理 → IF 闸门 → 04 共振评分 → 05 风控闸门 → 07 合并输出    │
└───────────────────────────────┬─────────────────────────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  推理层（LLM）                                                     │
│  02 数值分析 ∥ 03 Vision 全图 → 06 最终决策                         │
└───────────────────────────────┬─────────────────────────────────┘
                                ▼
                         decision_json
```

**设计原则：**
- **数值计算交给 Code**（EMA/RSI/ATR/趋势），减少 LLM 算错
- **形态识别交给 Vision LLM**（截图里的趋势线、K 线形态）
- **硬风控交给 Code**（置信度阈值、敞口上限），LLM 不能绕过
- **最终文案与价位交给 LLM**，但由 Code 兜底合并 JSON

---

## 三、节点拓扑（12 个节点）

```
[开始]
   │
   ▼
[01_校验与预处理]          Code
   │
   ▼
[IF validation_ok]         条件分支
   ├─ false ──► [End_错误]
   │
   └─ true ──┬──► [02_数值分析]      LLM（文本）
             └──► [03_Vision_All]   LLM（Vision，4 图）
                        │
                        ▼
                 [04_共振评分]        Code
                        │
                        ▼
                 [05_风控闸门]        Code
                        │
                        ▼
                 [06_最终决策]        LLM（文本）
                        │
                        ▼
                 [07_合并输出]        Code
                        │
                        ▼
                   [End]
```

| 阶段 | 节点 | 类型 | 并行 |
|------|------|------|------|
| 接入 | 开始 | Start | - |
| 校验 | 01_校验与预处理 | Code | - |
| 分流 | IF | IF/ELSE | - |
| 分析 | 02_数值分析 | LLM | 与 03 并行 |
| 分析 | 03_Vision_All | LLM+Vision | 与 02 并行 |
| 融合 | 04_共振评分 | Code | 等 02+03 完成 |
| 风控 | 05_风控闸门 | Code | - |
| 决策 | 06_最终决策 | LLM | - |
| 输出 | 07_合并输出 | Code | - |
| 结束 | End | End | - |

---

## 四、数据流（变量传递）

```
Start.kline_json ──────────────────────────► 01.preprocessed
Start.chart_images ────────────────────────► 03 (Vision 视觉变量)
Start.position_json ───────────────────────► 05, 06
Start.risk_profile / max_risk_pct ─────────► 05

01.preprocessed ─────┬────────────────────► 02, 04, 06, 07
01.validation_ok ────► IF

02.text ─────────────┬────────────────────► 04
03.text ─────────────┘

04.confluence ───────┬────────────────────► 05, 06, 07
05.risk_context ─────┼────────────────────► 06, 07
05.suggested_lots ───┼────────────────────► 07
06.text ─────────────┴────────────────────► 07

07.decision_json ────► End
```

---

## 五、逐节点设计细节

### 节点 0：开始（Start）

**职责：** 接收外部全部输入，不做处理。

| 变量 | 细节 |
|------|------|
| `kline_json` | 用 **Text** 类型，不用 Paragraph（避免换行破坏 JSON） |
| `position_json` | 同上 |
| `chart_images` | **File List**，限图片，固定 4 张，顺序 15m→1h→4h→1d |
| `risk_profile` | Select：`conservative` / `balanced` / `aggressive` |
| `max_risk_pct` | Number，默认 2 |

**细节点：**
- 不设 `chart_labels`，周期由数组下标约定
- API 调用时 `chart_images` 需先 upload 得 `upload_file_id`

---

### 节点 1：01_校验与预处理（Code）

**脚本：** `code-nodes/01_validate_and_preprocess.py`

**职责：**
1. 校验 JSON 合法性、四周期完整性、K 线数量
2. 计算技术指标：EMA20/50、RSI14、ATR14、趋势标签、支撑阻力、量能信号
3. 判断大周期 bias（1d+4h → bullish/bearish/mixed）

**输入：**
- `kline_json` ← Start

**输出：**
| 变量 | 含义 |
|------|------|
| `validation_ok` | `"true"` / `"false"` 字符串 |
| `validation_errors` | JSON 数组字符串 |
| `preprocessed` | 预处理结果 JSON 字符串 |

**细节点：**
- 每周期默认要求 ≥ 20 根 K 线（测试可改 `MIN_BARS`）
- `source` 必须为 `tradingview`
- Code 只用标准库，不用 pandas

**为何用 Code 而非 LLM：**
- 指标计算确定性高，LLM 容易算错数或幻觉

---

### 节点 2：IF 校验闸门

**条件：** `validation_ok` **等于** `true`（字符串比较）

**False 分支 → End_错误：**
```json
{
  "error": true,
  "validation_errors": ["15m K线不足 20 根"]
}
```

**细节点：**
- 用 Code 输出的字符串 `"true"`，不是布尔 true
- 错误分支直接 End，不浪费 LLM Token

---

### 节点 3：02_数值分析（LLM）— 与 03 并行

**Prompt：** `prompts/llm_numeric_analysis.txt`

**职责：** 基于 `preprocessed` 做多周期趋势解读、关键位、矛盾点

**配置：**
| 项 | 值 |
|----|-----|
| 模型 | 强文本模型 |
| 温度 | 0.1 |
| JSON 模式 | 开启 |
| 上下文 | `{{#01_校验与预处理.preprocessed#}}` |

**输出字段（LLM 应返回）：**
```json
{
  "overall_direction": "LONG|SHORT|NEUTRAL",
  "confidence": 0.0,
  "timeframe_view": {"15m":"...", "1h":"...", "4h":"...", "1d":"..."},
  "key_levels": {"support": [], "resistance": []},
  "entry_logic": "...",
  "conflicts": [],
  "summary": "..."
}
```

**细节点：**
- Prompt 强调「不编造数据」
- 大周期（1d/4h）权重在 Prompt 文字中声明
- 与 Vision 节点**并行**执行，缩短总耗时

---

### 节点 4：03_Vision_All（LLM + Vision）— 与 02 并行 ⭐

**Prompt：** `prompts/llm_vision_all_charts.txt`

**职责：** 一次分析 4 张 TradingView 截图（含成交量）

**配置：**
| 项 | 值 |
|----|-----|
| 模型 | **必须 Vision**（GPT-4o / Claude 3.5 Sonnet） |
| 温度 | 0.1 |
| JSON 模式 | 开启 |
| 视觉变量 | **开始.chart_images**（File List，4 图全传入） |

**Prompt 内置固定顺序：**
```
第1张=15m, 第2张=1h, 第3张=4h, 第4张=1d
```

**输出字段：**
```json
{
  "charts": [
    {"timeframe":"15m", "direction":"LONG", "confidence":0.7, "trend":"bullish", ...},
    {"timeframe":"1h", ...},
    {"timeframe":"4h", ...},
    {"timeframe":"1d", ...}
  ],
  "overall_chart_bias": "LONG",
  "summary": "..."
}
```

**细节点：**
- 视觉区必须绑定 `chart_images`，不是单文件
- 若 Dify 版本不支持 File List 进 Vision → 改用 **Iteration** 节点逐张分析，再用 Code 合并
- 4 图同时传入可能接近模型图片上限，建议单张 < 2MB
- 看不清的价格填 `null`，不要猜

**为何合并为一个 Vision 节点（方案 A）：**
- 减少 3 个节点、API 更简洁
- 模型可跨周期对比形态（如 4H 趋势 + 15M 入场）

---

### 节点 5：04_共振评分（Code）

**脚本：** `code-nodes/02_confluence_score.py`

**职责：** 融合三路信号，输出统一方向与置信度

**输入：**
| 变量 | 来源 |
|------|------|
| `preprocessed` | 01 |
| `numeric_analysis` | 02.text |
| `vision_all_charts` | 03.text |

**输出：**
| 变量 | 含义 |
|------|------|
| `confluence` | 共振结果 JSON |
| `vision_15m` ~ `vision_1d` | 拆分后的单周期 Vision 结果（供日志/扩展） |

**评分公式：**
```
最终分 = 代码趋势分×40% + Vision分×40% + 数值LLM分×20%

周期权重：
  1d: 25%  |  4h: 30%  |  1h: 25%  |  15m: 20%
```

**方向判定：**
- `final_score > 0.25` → LONG
- `final_score < -0.25` → SHORT
- 否则 → NEUTRAL

**细节点：**
- 必须等 **02 和 03 都完成** 再执行（用变量聚合器或双连线）
- 自动从 LLM 输出中提取 ` ```json ` 包裹的内容
- 多周期同向时 `confidence` +0.15（alignment bonus）

---

### 节点 6：05_风控闸门（Code）

**脚本：** `code-nodes/03_risk_gate.py`

**职责：** 结合持仓与共振结果，执行硬风控规则

**输入：**
| 变量 | 来源 |
|------|------|
| `position_json` | Start |
| `confluence` | 04 |
| `max_risk_pct` | Start |
| `risk_profile` | Start |

**输出：**
| 变量 | 含义 |
|------|------|
| `risk_gate_passed` | `"true"` / `"false"` |
| `risk_context` | 风控上下文 JSON |
| `suggested_lots` | 建议手数字符串 |

**硬规则（代码强制执行）：**

| 规则 | 条件 | 结果 |
|------|------|------|
| 低置信度 | confidence < 0.6 | gate_passed=false，建议 WAIT |
| 中性信号 | direction=NEUTRAL | gate_passed=false |
| 敞口上限 | 总持仓 ≥ 2 手 | 禁止新开仓 |
| 无止损 | 持仓 sl 为空 | 写入 warnings |
| 方向冲突 | 持仓方向与信号相反 | recommended_action=REDUCE |
| 保证金不足 | free_margin < risk_amount | gate_passed=false |

**手数估算：**
```
risk_amount = equity × (max_risk_pct × profile_multiplier / 100)
suggested_lots = risk_amount / (止损距离 × 每手点值)
```

**细节点：**
- `risk_profile` 系数：保守 0.5 / 中性 1.0 / 激进 1.5
- 有持仓时不会简单给 OPEN，会给 HOLD/ADD/REDUCE
- 此节点是 **LLM 不能绕过的安全阀**

---

### 节点 7：06_最终决策（LLM）

**Prompt：** `prompts/llm_final_decision.txt`

**职责：** 综合所有信息，输出完整交易建议 JSON

**输入变量：**
- `04_共振评分.confluence`
- `05_风控闸门.risk_context`
- `开始.position_json`
- `01_校验与预处理.preprocessed`

**配置：** 温度 0.1，JSON 模式

**Prompt 硬约束：**
- 若 `risk_context.gate_passed=false` → `recommended_action` 不得为 OPEN/ADD
- 无止损持仓必须在 `risk_warnings` 中提醒
- 止损参考 1h ATR14 的 1~2 倍

**输出：** 完整 `decision` / `levels` / `position_sizing` / `analysis` / `risk_warnings` / `human_readable_summary`

**细节点：**
- 这是唯一生成「人话报告」的节点
- 价位由 LLM 结合 preprocessed 中的支撑阻力给出
- 若 JSON 不稳定，靠 07 节点兜底

---

### 节点 8：07_合并输出（Code）

**脚本：** `code-nodes/04_merge_output.py`

**职责：**
1. 从 06 的 text 中提取 JSON（兼容 Markdown 包裹）
2. 合并 05 的风控结果、建议手数
3. 输出最终 `decision_json`

**为何需要此节点：**
- LLM 有时输出 ` ```json ... ``` `，或字段缺失
- Code 兜底保证 API 返回始终可 `json.loads`

---

### 节点 9：End

**输出变量：** `decision_json` ← `07_合并输出.decision_json`

---

## 六、并行与汇聚细节

### 02 与 03 并行

```
IF(true) ──┬──► 02_数值分析
           └──► 03_Vision_All
```

- 两路互不依赖，同时跑，节省约 30~50% 时间
- Vision 通常更慢，总耗时取决于 03

### 汇聚到 04

**方式 A（推荐）：** 画布上将 02、03 都连到 04，Dify 自动等待两路完成

**方式 B：** 插入 **变量聚合器（Variable Aggregator）**
- 聚合 `02.text` 和 `03.text`
- 再连到 04

---

## 七、模型与 Token 预算

| 节点 | 模型类型 | 预估 Token | 耗时 |
|------|----------|------------|------|
| 02_数值分析 | 文本 | 2k~4k | 5~15s |
| 03_Vision_All | Vision×4图 | 8k~15k | 20~60s |
| 06_最终决策 | 文本 | 3k~6k | 10~20s |
| Code×4 | - | 0 | <2s |

**单次总耗时：** 约 40~90s（blocking 模式）

**细节点：**
- worker 内存建议 ≥ 4GB
- Cloudflare 限制 blocking 约 100s，超时改 `streaming`
- Vision 4 图是 Token 大头，图片分辨率不宜过高

---

## 八、输出语义说明

| 字段 | 含义 | 示例 |
|------|------|------|
| `direction` | 市场观点 | LONG / SHORT / NEUTRAL |
| `recommended_action` | 结合持仓后的操作 | OPEN / HOLD / WAIT / REDUCE |
| `confidence` | 信号置信度 0~1 | 0.72 |
| `entry_zone` | 建议入场区间 | [2355, 2358] |
| `stop_loss` | 止损价 | 2348 |
| `take_profit` | 止盈目标 | [2370, 2385] |
| `suggested_lots` | 建议手数 | 0.05 |

**direction vs recommended_action：**
- `direction=LONG` + 已有同向持仓 → `recommended_action=HOLD` 或 `ADD`
- `direction=LONG` + `gate_passed=false` → `recommended_action=WAIT`

---

## 九、搭建顺序（推荐）

```
1. 配好模型供应商（文本 + Vision）
2. 确认 sandbox 可用
3. 建 Workflow 应用 + Start 5 变量
4. 搭 01 Code → IF → End错误
5. 搭 02 LLM + 03 Vision（并行）
6. 搭 04 Code（汇聚）
7. 搭 05 Code → 06 LLM → 07 Code → End
8. 用 sample 数据控制台跑通
9. 发布，拿 API Key
10. 用 analyze_gold.py 测 API
```

---

## 十、验收清单

- [ ] 错误 K 线被 01 拦截，返回 error JSON
- [ ] 02 输出合法 JSON，不编造价格
- [ ] 03 能读到 4 张图并分周期分析
- [ ] 04 共振分合理（同向时 confidence 更高）
- [ ] 05 有持仓时不会无脑 OPEN
- [ ] confidence < 0.6 时 06 给 WAIT
- [ ] 07 输出可被 `json.loads` 解析
- [ ] API 调用与控制台结果一致

---

## 十一、常见踩坑

| 现象 | 原因 | 处理 |
|------|------|------|
| Code 节点报错 | sandbox 未启动 | `docker compose ps` 检查 |
| Vision 无图 | 未绑定 chart_images | LLM 节点视觉区配置 |
| 周期错乱 | 上传顺序错 | 固定 15m→1h→4h→1d |
| JSON 解析失败 | LLM 包了 Markdown | 07 节点兜底；或开 JSON Schema |
| API 400 files | 缺顶层 files 数组 | 脚本加 `--no-files-array` 对比 |
| 中英文乱码 | ensure_ascii | Code 已处理 |
| 分析太慢 | Vision 4 图 | 降分辨率；或改 streaming |

---

## 十二、后续扩展（Phase 2+）

| 扩展 | 插入位置 | 说明 |
|------|----------|------|
| 知识库 RAG | 06 之前 | 交易规则、禁交易时段 |
| 新闻日历 | 05 之前 | 重大数据前强制 WAIT |
| HTTP 日志 | End 之后 | 审计 decision_json |
| 迭代 Vision | 替换 03 | 兼容不支持 File List 的 Dify 版本 |
| 自动下单 | End 之后独立服务 | 不在 Dify 内执行 |

---

## 十三、文件索引

| 文件 | 用途 |
|------|------|
| `code-nodes/01_validate_and_preprocess.py` | 节点 01 |
| `code-nodes/02_confluence_score.py` | 节点 04 |
| `code-nodes/03_risk_gate.py` | 节点 05 |
| `code-nodes/04_merge_output.py` | 节点 07 |
| `prompts/llm_numeric_analysis.txt` | 节点 02 |
| `prompts/llm_vision_all_charts.txt` | 节点 03 |
| `prompts/llm_final_decision.txt` | 节点 06 |
| `schemas/output_decision.schema.json` | 输出 Schema |
