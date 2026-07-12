# Dify 量化交易工作流：输入格式 + 各节点 Prompt

本文给出可直接粘贴进 Dify 的节点 Prompt，以及 Start / 上游系统必须遵守的输入参数格式。

---

## 0. 工作流节点一览

| 顺序 | 节点 | 类型 | 作用 |
|------|------|------|------|
| 1 | Start | 开始 | 声明全部输入变量 |
| 2 | Validate & Features | 代码执行 | 校验输入、裁剪 K 线、计算特征摘要 |
| 3 | MTF Structure | LLM | 多周期结构分析（只看数值） |
| 4 | Chart Confirm | LLM（Vision） | 四张 K 线截图形态确认 |
| 5 | Account Risk | LLM | 账户/持仓/风控约束 |
| 6 | Decision Merge | LLM | 合成最终交易建议（强制 JSON） |
| 7 | End | 结束 | 输出最终 JSON |

变量引用约定（Dify）：`{{#node_id.var#}}`。下文用逻辑名，落地时替换为实际节点变量。

---

## 1. 输入参数格式（Start 节点）

### 1.1 变量清单

| 变量名 | Dify 类型 | 必填 | 说明 |
|--------|-----------|------|------|
| `symbol` | 文本 Text | 是 | 交易对，如 `BTCUSDT` |
| `exchange` | 文本 Text | 否 | 交易所，如 `binance` |
| `risk_profile` | 文本 Text | 否 | `conservative` / `normal` / `aggressive`，默认 `normal` |
| `macro_context` | 段落 Paragraph | 否 | 宏观/事件摘要纯文本 |
| `klines_15m` | 段落 Paragraph | 是 | 15m K 线 JSON 字符串，≥100 根 |
| `klines_1h` | 段落 Paragraph | 是 | 1h K 线 JSON 字符串，≥100 根 |
| `klines_4h` | 段落 Paragraph | 是 | 4h K 线 JSON 字符串，≥100 根 |
| `klines_1d` | 段落 Paragraph | 是 | 1d K 线 JSON 字符串，≥100 根 |
| `chart_15m` | 单文件 File / 图片 Image | 是 | 近约 100 根 15m K 线截图 |
| `chart_1h` | 单文件 File / 图片 Image | 是 | 近约 100 根 1h K 线截图 |
| `chart_4h` | 单文件 File / 图片 Image | 是 | 近约 100 根 4h K 线截图 |
| `chart_1d` | 单文件 File / 图片 Image | 是 | 近约 100 根 1d K 线截图 |
| `account` | 段落 Paragraph | 是 | 账户与持仓 JSON 字符串 |
| `as_of` | 文本 Text | 否 | ISO8601 时间戳；缺省用运行时刻 |

### 1.2 单根 K 线对象（`Bar`）

```json
{
  "t": 1710000000000,
  "o": 64000.1,
  "h": 64210.5,
  "l": 63880.2,
  "c": 64120.0,
  "v": 1234.56
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `t` | number | 是 | 开盘时间，毫秒 Unix 时间戳 |
| `o` | number | 是 | 开盘价 |
| `h` | number | 是 | 最高价 |
| `l` | number | 是 | 最低价 |
| `c` | number | 是 | 收盘价 |
| `v` | number | 是 | 成交量（标的数量或报价数量均可，全流程保持一致） |

可选扩展（有则更好，代码节点可选用）：

```json
{
  "t": 1710000000000,
  "o": 64000.1,
  "h": 64210.5,
  "l": 63880.2,
  "c": 64120.0,
  "v": 1234.56,
  "qv": 79012345.0,
  "closed": true
}
```

### 1.3 周期 K 线数组（`klines_*`）

`klines_15m` / `klines_1h` / `klines_4h` / `klines_1d` 均为 **JSON 数组字符串**，要求：

- 至少 100 根，建议 100–150 根
- 按 `t` **升序**
- `h >= max(o,c)`，`l <= min(o,c)`
- 同一周期内 `t` 严格递增、无重复

完整示例（结构示意，实际应 ≥100 根）：

```json
[
  {"t": 1710000000000, "o": 64000.1, "h": 64210.5, "l": 63880.2, "c": 64120.0, "v": 1234.56},
  {"t": 1710000900000, "o": 64120.0, "h": 64300.0, "l": 64050.0, "c": 64250.0, "v": 980.12}
]
```

Dify Start 里类型选「段落」，调用方传入上述 JSON 的字符串形式（不要包一层多余字段）。

### 1.4 截图（`chart_*`）

| 规则 | 要求 |
|------|------|
| 内容 | 对应周期最近约 100 根 K 线主图 |
| 清晰度 | 价格轴、时间轴可读；尽量含均线/成交量（若交易软件默认有） |
| 格式 | png / jpg / webp |
| 标注 | 图上可有交易所自带指标；不要手写交易指令贴纸 |
| 一致性 | 截图时间窗口应与对应 `klines_*` 最新一段大致对齐 |

### 1.5 账户对象（`account`）

```json
{
  "balance": 10000.0,
  "equity": 10250.0,
  "available": 8000.0,
  "currency": "USDT",
  "leverage": 5,
  "positions": [
    {
      "id": "pos_1",
      "symbol": "BTCUSDT",
      "side": "long",
      "entry_price": 64000.0,
      "qty": 0.15,
      "mark_price": 64800.0,
      "unrealized_pnl": 120.0,
      "unrealized_pnl_pct": 1.25,
      "tp": 66000.0,
      "sl": 63000.0,
      "opened_at": "2026-07-11T10:00:00Z"
    }
  ],
  "open_orders": []
}
```

#### 账户级字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `balance` | number | 是 | 钱包余额 |
| `equity` | number | 是 | 权益（含未实现盈亏） |
| `available` | number | 是 | 可用保证金/可用余额 |
| `currency` | string | 是 | 计价货币，如 `USDT` |
| `leverage` | number | 否 | 当前杠杆，缺省按 1 |
| `positions` | array | 是 | 持仓列表；无持仓传 `[]` |
| `open_orders` | array | 否 | 当前挂单；无则 `[]` |

#### `positions[]` 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | string | 是 | 持仓唯一 ID，输出回写用 |
| `symbol` | string | 是 | 交易对 |
| `side` | string | 是 | 仅允许 `long` 或 `short` |
| `entry_price` | number | 是 | 开仓均价 |
| `qty` | number | 是 | 持仓数量（>0） |
| `mark_price` | number | 否 | 标记/最新价；缺省可用最新 K 收盘价 |
| `unrealized_pnl` | number | 否 | 未实现盈亏（计价货币） |
| `unrealized_pnl_pct` | number | 否 | 未实现盈亏百分比 |
| `tp` | number \| null | 否 | 当前止盈价；未设置传 `null` |
| `sl` | number \| null | 否 | 当前止损价；未设置传 `null` |
| `opened_at` | string | 否 | ISO8601 开仓时间 |

#### `open_orders[]` 可选字段

```json
{
  "id": "ord_1",
  "symbol": "BTCUSDT",
  "side": "buy",
  "order_type": "limit",
  "price": 64000,
  "qty": 0.05,
  "reduce_only": false
}
```

### 1.6 宏观文本（`macro_context`）

纯文本即可，建议结构：

```text
日期: 2026-07-12
事件: 本周无重大利率决议
风险偏好: 中性
备注: BTC ETF 净流入连续 3 日为正；美元指数震荡
```

无宏观信息时传空字符串 `""`。

### 1.7 一次完整调用示例（逻辑载荷）

```json
{
  "symbol": "BTCUSDT",
  "exchange": "binance",
  "risk_profile": "normal",
  "as_of": "2026-07-12T06:20:00Z",
  "macro_context": "本周无重大利率决议；风险偏好中性。",
  "klines_15m": "[{\"t\":1710000000000,\"o\":64000,\"h\":64210,\"l\":63880,\"c\":64120,\"v\":1234}]",
  "klines_1h": "[...]",
  "klines_4h": "[...]",
  "klines_1d": "[...]",
  "account": "{\"balance\":10000,\"equity\":10250,\"available\":8000,\"currency\":\"USDT\",\"leverage\":5,\"positions\":[...]}",
  "chart_15m": "<image file>",
  "chart_1h": "<image file>",
  "chart_4h": "<image file>",
  "chart_1d": "<image file>"
}
```

说明：在 Dify API 调用里，段落类字段传字符串；图片按 Dify 文件上传 / vision 附件方式传。

---

## 2. 代码节点：Validate & Features

> 此节点不是 Prompt，但是后续 Prompt 的输入来源。建议输出以下 JSON 字符串变量。

### 2.1 建议输出变量

| 变量 | 说明 |
|------|------|
| `ok` | bool，校验是否通过 |
| `error` | 失败原因；成功为空 |
| `features_json` | 各周期特征 + 多周期摘要 + 规范化账户 |

### 2.2 `features_json` 目标结构

```json
{
  "symbol": "BTCUSDT",
  "as_of": "2026-07-12T06:20:00Z",
  "risk_profile": "normal",
  "macro_context": "...",
  "timeframes": {
    "m15": {
      "bars_used": 120,
      "last_close": 64800,
      "ema20": 64650,
      "ema50": 64300,
      "ema200": 62000,
      "atr14": 180,
      "atr_pct": 0.28,
      "rsi14": 58.2,
      "macd_hist": 12.5,
      "structure": "hh_hl",
      "recent_high": 65200,
      "recent_low": 63800,
      "last_n_bars": []
    },
    "h1": {},
    "h4": {},
    "d1": {}
  },
  "mtf_summary": {
    "aligned": false,
    "higher_tf_bias": "bullish",
    "conflict_note": "D1/H4 偏多，M15 短调"
  },
  "account_norm": {
    "equity": 10250,
    "available": 8000,
    "leverage": 5,
    "positions": []
  }
}
```

每个周期的 `last_n_bars` 建议只放最近 **20–30** 根原始 K，避免撑爆上下文。

校验失败时直接短路到 End，输出：

```json
{
  "meta": {
    "symbol": "BTCUSDT",
    "bias": "neutral",
    "confidence": 0,
    "summary": "insufficient_data"
  },
  "position_actions": [],
  "new_orders": [],
  "no_trade_reasons": ["input_validation_failed: <error>"]
}
```

---

## 3. Node A — 多周期结构分析 Prompt

**节点类型**：LLM（文本）  
**模型建议**：强推理文本模型  
**temperature**：0.2  
**输入**：`features_json`（来自代码节点）

### System Prompt

```text
你是一名资深量化交易员兼多周期结构分析师。你只根据提供的数值特征与最近K线片段做市场结构判断，不给出最终下单指令，不编造未提供的数据。

硬性规则：
1. 只使用用户消息中的 JSON 数据；缺失则明确写 unknown，不要脑补价格。
2. 高周期决定方向偏见，低周期描述节奏与触发；出现冲突时必须写清 conflict。
3. 关键位必须来自数据中的 recent_high/recent_low、EMA 或 last_n_bars 高低点，并给出大致价格。
4. 输出必须是合法 JSON，不要 Markdown，不要注释，不要额外解释。
5. confidence 为 0~1；信息不足时降低 confidence，而不是强行给方向。
```

### User Prompt

```text
请基于以下多周期特征，输出市场结构分析 JSON。

交易标的: {{#start.symbol#}}
风险偏好: {{#start.risk_profile#}}
宏观摘要: {{#start.macro_context#}}

特征数据:
{{#validate.features_json#}}

严格按以下 Schema 输出：
{
  "bias": "bullish|bearish|neutral",
  "confidence": 0.0,
  "mtf": {
    "m15": "up|down|range",
    "h1": "up|down|range",
    "h4": "up|down|range",
    "d1": "up|down|range"
  },
  "key_levels": {
    "support": [0],
    "resistance": [0]
  },
  "structure_notes": "用中文简述多周期结构，不超过120字",
  "invalidation": "用中文给出结构失效条件，必须含具体价格或条件",
  "preferred_setup": "continuation|pullback_entry|breakout|mean_reversion|no_setup",
  "conflict": "若无冲突填空字符串，否则说明冲突"
}
```

---

## 4. Node B — K 线截图确认 Prompt（Vision）

**节点类型**：LLM（开启视觉 / 多模态）  
**模型建议**：支持图片的模型  
**temperature**：0.2  
**输入变量**：`chart_15m`、`chart_1h`、`chart_4h`、`chart_1d`，以及 Node A 输出

### System Prompt

```text
你是一名资深价格行为交易员。你将看到同一标的四个时间周期的K线截图（15m、1h、4h、1d）。你的任务是做形态与结构确认，而不是给出仓位或下单指令。

硬性规则：
1. 只描述图中可见信息；看不清就写 unclear，不要猜测精确到个位数的价格。
2. 分别评价四个周期，再给出与数值分析结论的一致/冲突判断。
3. 不要输出开仓、平仓、止盈止损修改建议。
4. 输出必须是合法 JSON，不要 Markdown。
5. 每张图给出 confidence（0~1）。
```

### User Prompt

```text
标的: {{#start.symbol#}}

以下是数值侧多周期结构结论（供交叉验证，不是必须服从）：
{{#mtf_structure.text#}}

请分析这四张图：
- 图1 = 15分钟（近约100根）
- 图2 = 1小时
- 图3 = 4小时
- 图4 = 1天

【在 Dify 中把 chart_15m / chart_1h / chart_4h / chart_1d 作为图片附件按顺序加入本消息】

严格按以下 Schema 输出：
{
  "charts": {
    "m15": {
      "trend": "up|down|range|unclear",
      "pattern": "简短形态描述",
      "visible_levels": ["可见支撑/阻力的大致描述"],
      "confidence": 0.0
    },
    "h1": {
      "trend": "up|down|range|unclear",
      "pattern": "",
      "visible_levels": [],
      "confidence": 0.0
    },
    "h4": {
      "trend": "up|down|range|unclear",
      "pattern": "",
      "visible_levels": [],
      "confidence": 0.0
    },
    "d1": {
      "trend": "up|down|range|unclear",
      "pattern": "",
      "visible_levels": [],
      "confidence": 0.0
    }
  },
  "agree_with_numeric": true,
  "disagreement": "若一致填空字符串，否则说明哪里不一致",
  "visual_summary": "用中文总结视觉结论，不超过100字"
}
```

> Dify 落地提示：若单节点多图不稳定，可拆成 4 个 Vision 节点再在下游用代码/模板合并为上述结构。

---

## 5. Node C — 账户与风控 Prompt

**节点类型**：LLM（文本）  
**temperature**：0.1  
**输入**：规范化账户 + 波动特征 + 风险偏好

### System Prompt

```text
你是一名量化交易风控官。根据账户权益、持仓、杠杆与当前波动，评估现有仓位健康度，并给出风险约束。你不决定最终交易方向，只输出风控边界。

硬性规则：
1. 风险口径以 equity 为分母。
2. risk_profile 约束：
   - conservative: 单笔最大风险 ≤ 0.5% equity；总风险 ≤ 1.5%
   - normal: 单笔 ≤ 1.0%；总风险 ≤ 2.5%
   - aggressive: 单笔 ≤ 1.5%；总风险 ≤ 4.0%
3. 已有同向仓位时，优先评估是否允许加仓；默认偏谨慎。
4. 若可用资金不足、杠杆过高、止损缺失，必须明确限制新开仓。
5. 输出合法 JSON，不要 Markdown。
```

### User Prompt

```text
标的: {{#start.symbol#}}
风险偏好: {{#start.risk_profile#}}

规范化账户与波动特征（来自代码节点）:
{{#validate.features_json#}}

市场结构摘要（来自多周期分析）:
{{#mtf_structure.text#}}

严格按以下 Schema 输出：
{
  "account_heat_pct": 0.0,
  "per_position": [
    {
      "position_id": "pos_1",
      "risk_to_sl_pct_equity": 0.0,
      "tp_distance_pct": 0.0,
      "sl_distance_pct": 0.0,
      "health": "healthy|extended|invalid_sl|no_sl|oversize",
      "note": "中文简述"
    }
  ],
  "allow_new_order": true,
  "max_new_risk_pct": 0.0,
  "max_new_notional": 0.0,
  "max_new_qty": 0.0,
  "constraints": [
    "约束条文，中文"
  ],
  "preferred_position_management": "defend|trail|take_partial|flat_asap|hold"
}
```

计算说明（写进节点「上下文」或代码预计算更佳）：

- 若有 `sl`：多头风险 ≈ `(mark_price - sl) * qty`；空头相反  
- `account_heat_pct` ≈ 所有持仓风险合计 / equity * 100  
- `max_new_qty` 可按 `max_new_risk_pct` 与 ATR/建议止损距离估算；算不清则返回 0 并在 constraints 说明  

---

## 6. Node D — 决策合成 Prompt（最终输出）

**节点类型**：LLM（文本）  
**temperature**：0.15  
**必须开启**：JSON 输出 / Structured Output（若 Dify 版本支持）

### System Prompt

```text
你是一名资深量化交易员。你将综合：多周期数值结构、K线截图确认、账户风控约束、宏观摘要，给出可执行建议。

你的建议必须覆盖且仅覆盖两类动作：
1) 现有持仓如何处理：持有、全平、减仓、只减不开、修改止盈止损；
2) 是否挂新单：开多/开空，或明确 skip。

硬性规则：
1. 先处理持仓，再考虑新单。
2. 高周期定方向，低周期找触发；多周期冲突时，不加仓、不逆高周期重仓开单。
3. 必须遵守风控节点的 allow_new_order、max_new_risk_pct、constraints；冲突时以风控为准。
4. 无持仓则 position_actions 可为 []。
5. 不建议开仓时，new_orders 必须包含一个 action=skip 的对象，或返回 [] 并在 no_trade_reasons 说明。
6. 修改 TP/SL 时必须给出具体价格；全平/减仓必须说明 urgency。
7. 禁止编造账户中不存在的 position_id。
8. 所有 reason 用中文，短句，指向证据（周期/结构/风控/宏观）。
9. 只输出合法 JSON，不要 Markdown，不要额外文本。
```

### User Prompt

```text
请生成最终交易决策 JSON。

基础信息:
- symbol: {{#start.symbol#}}
- exchange: {{#start.exchange#}}
- as_of: {{#start.as_of#}}
- risk_profile: {{#start.risk_profile#}}
- macro_context: {{#start.macro_context#}}

【1. 多周期结构分析】
{{#mtf_structure.text#}}

【2. 截图视觉确认】
{{#chart_confirm.text#}}

【3. 账户风控】
{{#account_risk.text#}}

【4. 规范化账户与特征】
{{#validate.features_json#}}

严格按以下 Schema 输出：
{
  "meta": {
    "symbol": "BTCUSDT",
    "as_of": "2026-07-12T06:20:00Z",
    "bias": "bullish|bearish|neutral",
    "confidence": 0.0,
    "horizon": "intraday|swing",
    "summary": "一句话中文结论：持仓怎么处理 + 是否开新仓"
  },
  "market_view": {
    "mtf": {
      "m15": "up|down|range",
      "h1": "up|down|range",
      "h4": "up|down|range",
      "d1": "up|down|range"
    },
    "key_levels": {
      "support": [0],
      "resistance": [0]
    },
    "invalidation": "结构失效条件",
    "macro_notes": "宏观如何影响本次决策"
  },
  "position_actions": [
    {
      "position_id": "pos_1",
      "symbol": "BTCUSDT",
      "side": "long|short",
      "action": "hold|close_all|close_partial|modify_tp_sl|reduce_only",
      "close_qty": null,
      "close_pct": null,
      "new_tp": null,
      "new_sl": null,
      "urgency": "now|on_touch|wait_confirm",
      "reason": "中文原因",
      "conditions": ["触发/失效条件"]
    }
  ],
  "new_orders": [
    {
      "action": "open|skip",
      "symbol": "BTCUSDT",
      "side": "long|short",
      "order_type": "limit|market|stop",
      "entry": null,
      "qty": null,
      "qty_pct_equity": null,
      "tp": null,
      "sl": null,
      "risk_reward": null,
      "max_risk_usdt": null,
      "validity": "until_cancel|session|bars_20",
      "reason": "中文原因",
      "do_not_open_if": ["否决条件"]
    }
  ],
  "risk": {
    "account_heat_pct": 0.0,
    "max_new_risk_pct": 0.0,
    "notes": "风控备注"
  },
  "no_trade_reasons": []
}

字段约束：
- action=hold 时：close_qty/close_pct/new_tp/new_sl 可为 null；仍可建议保持原 TP/SL。
- action=close_all 时：close_pct=100 或 close_qty=全部数量；new_tp/new_sl 为 null。
- action=close_partial 时：close_qty 或 close_pct 必须二选一有值。
- action=modify_tp_sl 时：new_tp 与 new_sl 至少一个有值。
- action=reduce_only 时：只允许减仓相关挂单逻辑，不得暗示加仓。
- new_orders.action=skip 时：side/entry/qty/tp/sl 等可为 null，但 reason 必填。
- new_orders.action=open 时：side、order_type、entry、qty、tp、sl、max_risk_usdt、reason 必填。
- 若 allow_new_order=false，则不得输出 action=open。
```

---

## 7. 最终输出枚举速查

| 字段 | 允许值 |
|------|--------|
| `meta.bias` | `bullish` / `bearish` / `neutral` |
| `meta.horizon` | `intraday` / `swing` |
| `mtf.*` | `up` / `down` / `range` |
| `position_actions.action` | `hold` / `close_all` / `close_partial` / `modify_tp_sl` / `reduce_only` |
| `position_actions.urgency` | `now` / `on_touch` / `wait_confirm` |
| `new_orders.action` | `open` / `skip` |
| `new_orders.side` | `long` / `short` |
| `new_orders.order_type` | `limit` / `market` / `stop` |
| `new_orders.validity` | `until_cancel` / `session` / `bars_20` |

---

## 8. Dify 粘贴顺序建议

1. 建 Start，按 **§1** 建齐变量（含 4 段 K 线 JSON、4 张图、account）。  
2. 加代码节点，校验并产出 `features_json`。  
3. 粘贴 **§3** 为 MTF Structure。  
4. 粘贴 **§4** 为 Chart Confirm（挂四图）。  
5. 粘贴 **§5** 为 Account Risk。  
6. 粘贴 **§6** 为 Decision Merge；开启 JSON 模式。  
7. End 输出 Decision Merge 的文本/JSON。  

若需我下一步补「代码节点完整 Python」或「可导入 DSL」，可在此文档后续追加。
