# Dify 工作流输入参数规范（最终版）

基于全部沟通结论：
- **方案 A**：`chart_images` File List（4 图合并为一个参数）
- **图片传参**：本地部署优先 **`local_file`**（先 upload 再引用），不用本地磁盘路径 / `localhost` URL
- **输出**：交易方向 + 结构化建议（非自动下单）

---

## 一、Start 节点变量（Dify 画布配置）

| 变量名 | Dify 类型 | 必填 | 默认值 | 说明 |
|--------|-----------|------|--------|------|
| `kline_json` | 文本 Text | ✅ | - | 多周期 OHLCV，JSON **字符串** |
| `position_json` | 文本 Text | ✅ | - | 账户持仓，JSON **字符串** |
| `chart_images` | **文件列表 File List** | ✅ | - | 4 张图，限图片类型 |
| `chart_labels` | 文本 Text | ✅ | `["15m","1h","4h","1d"]` | 与图片顺序对应的 JSON 数组字符串 |
| `risk_profile` | 下拉 Select | ❌ | `balanced` | `conservative` / `balanced` / `aggressive` |
| `max_risk_pct` | 数字 Number | ❌ | `2` | 单笔最大风险占净值百分比 |

### `chart_images` 上传顺序（固定）

| 下标 | 周期 | 建议文件名 |
|------|------|------------|
| `[0]` | 15m | `xau_15m.png` |
| `[1]` | 1h | `xau_1h.png` |
| `[2]` | 4h | `xau_4h.png` |
| `[3]` | 1d | `xau_1d.png` |

截图要求：TradingView XAUUSD，含 K 线主图 + 成交量副图，PNG/JPG，单张 < 2MB。

---

## 二、`kline_json` 结构

类型：**字符串**（API 调用时需 `json.dumps` 压缩为一行）

解析后结构：

```json
{
  "symbol": "XAUUSD",
  "source": "tradingview",
  "timestamp": "2026-07-10T05:00:00Z",
  "timeframes": {
    "15m": {
      "count": 30,
      "bars": [
        {"t": 1720613100, "o": 2356.5, "h": 2358.2, "l": 2355.8, "c": 2357.8, "v": 11800}
      ]
    },
    "1h":  { "count": 30, "bars": [/* ... */] },
    "4h":  { "count": 30, "bars": [/* ... */] },
    "1d":  { "count": 30, "bars": [/* ... */] }
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `symbol` | string | 交易品种，如 `XAUUSD` |
| `source` | string | 固定 `tradingview` |
| `timestamp` | string | 数据快照时间 ISO8601 |
| `timeframes` | object | 必须含 `15m` `1h` `4h` `1d` 四个 key |
| `timeframes.*.bars` | array | 每周期 ≥ 20 根（测试可放宽） |
| `timeframes.*.bars[].t` | int | Unix 时间戳（秒） |
| `timeframes.*.bars[].o/h/l/c` | number | 开/高/低/收 |
| `timeframes.*.bars[].v` | number | 成交量 |
| `timeframes.*.count` | int | 等于 `bars.length` |

完整样例：`api-examples/sample_kline.json`  
Schema：`schemas/kline_input.schema.json`

---

## 三、`position_json` 结构

类型：**字符串**

解析后结构：

```json
{
  "account": {
    "balance": 10000,
    "equity": 10070,
    "margin_used": 234.0,
    "free_margin": 9836.0,
    "currency": "USD"
  },
  "positions": [
    {
      "ticket": "10001",
      "symbol": "XAUUSD",
      "side": "BUY",
      "lots": 0.1,
      "open_price": 2340.0,
      "current_price": 2357.8,
      "sl": 2335.0,
      "tp": 2370.0,
      "profit": 178.0,
      "open_time": "2026-07-10T02:00:00Z"
    }
  ],
  "pending_orders": []
}
```

空仓时 `"positions": []`，`"pending_orders": []`。

完整样例：`api-examples/sample_position.json`  
Schema：`schemas/position_input.schema.json`

---

## 四、`chart_images` 结构（API 调用）

### 推荐：local_file（本地部署）

图片须**先上传**到 Dify，不能在 `inputs` 里传文件路径或 base64。

**步骤 1** — 上传（每张图一次）：

```http
POST /v1/files/upload
Authorization: Bearer app-xxxxxxxx
Content-Type: multipart/form-data

file=<图片二进制>
user=gold-trader-001
```

响应：`{"id": "upload_file_id 的 UUID"}`

**步骤 2** — 在工作流 inputs 中传引用数组：

```json
"chart_images": [
  {
    "type": "image",
    "transfer_method": "local_file",
    "upload_file_id": "a1111111-1111-1111-1111-111111111111"
  },
  {
    "type": "image",
    "transfer_method": "local_file",
    "upload_file_id": "b2222222-2222-2222-2222-222222222222"
  },
  {
    "type": "image",
    "transfer_method": "local_file",
    "upload_file_id": "c3333333-3333-3333-3333-333333333333"
  },
  {
    "type": "image",
    "transfer_method": "local_file",
    "upload_file_id": "d4444444-4444-4444-4444-444444444444"
  }
]
```

| 字段 | 必填 | 值 |
|------|------|-----|
| `type` | ✅ | 固定 `"image"` |
| `transfer_method` | ✅ | 固定 `"local_file"` |
| `upload_file_id` | ✅ | `/v1/files/upload` 返回的 `id` |

### 不推荐本地使用：remote_url

仅当图片在 **Dify 容器可通过 HTTP 访问** 的地址时（如同 docker-compose 内的 MinIO/Nginx）：

```json
{
  "type": "image",
  "transfer_method": "remote_url",
  "url": "http://minio:9000/charts/xau_15m.png"
}
```

❌ 不可用：本地磁盘路径、`file://`、`http://localhost/...`（容器访问不到宿主机 localhost）

---

## 五、`chart_labels` 结构

类型：**字符串**（内容是 JSON 数组的文本）

```
["15m","1h","4h","1d"]
```

API 中需转义：

```json
"chart_labels": "[\"15m\",\"1h\",\"4h\",\"1d\"]"
```

---

## 六、风控参数

| 变量 | 类型 | 可选值 | 默认 | 说明 |
|------|------|--------|------|------|
| `risk_profile` | string | `conservative` / `balanced` / `aggressive` | `balanced` | 风险风格系数 |
| `max_risk_pct` | number | 0.1 ~ 10 | `2` | 单笔最大亏损占净值 % |

---

## 七、API 完整请求体

```json
{
  "inputs": {
    "kline_json": "{\"symbol\":\"XAUUSD\",\"source\":\"tradingview\",\"timestamp\":\"2026-07-10T05:00:00Z\",\"timeframes\":{...}}",
    "position_json": "{\"account\":{\"balance\":10000,\"equity\":10070,\"margin_used\":234.0,\"free_margin\":9836.0,\"currency\":\"USD\"},\"positions\":[...],\"pending_orders\":[]}",
    "chart_images": [
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_15M"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1H"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_4H"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1D"}
    ],
    "chart_labels": "[\"15m\",\"1h\",\"4h\",\"1d\"]",
    "risk_profile": "balanced",
    "max_risk_pct": 2
  },
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
```

### 部分 Dify 版本额外需要顶层 `files`

```json
{
  "inputs": { "...同上..." },
  "files": [
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "ID_15M"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1H"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "ID_4H"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1D"}
  ],
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
```

**注意：**
- `user` 与 upload 时一致
- `Authorization: Bearer app-xxxxxxxx` 使用 **Workflow 应用** 的 API Key

---

## 八、Dify 控制台手动运行

| 字段 | 填法 |
|------|------|
| `kline_json` | 粘贴 `sample_kline.json` 全文 |
| `position_json` | 粘贴 `sample_position.json` 全文 |
| `chart_images` | 一次选 4 张图（15m→1h→4h→1d 顺序） |
| `chart_labels` | `["15m","1h","4h","1d"]` |
| `risk_profile` | `balanced` |
| `max_risk_pct` | `2` |

---

## 九、输出参数（End 节点）

| 输出名 | 类型 | 说明 |
|--------|------|------|
| `decision_json` | string | 结构化决策 JSON 字符串，需二次解析 |

解析后主要字段：

```json
{
  "decision": {
    "direction": "LONG | SHORT | NEUTRAL",
    "confidence": 0.72,
    "recommended_action": "OPEN | ADD | REDUCE | CLOSE | HOLD | WAIT",
    "order_type_suggestion": "MARKET | LIMIT | STOP | NONE"
  },
  "levels": {
    "entry_zone": [2355.0, 2358.0],
    "stop_loss": 2348.0,
    "take_profit": [2370.0],
    "invalidation_level": 2345.0
  },
  "position_sizing": {
    "suggested_lots": 0.05,
    "risk_amount": 200,
    "risk_percent": 2.0
  },
  "analysis": { "...": "..." },
  "risk_warnings": ["..."],
  "human_readable_summary": "..."
}
```

Schema：`schemas/output_decision.schema.json`

---

## 十、参数总览（速查）

```
inputs
├── kline_json          string   必填   多周期 K 线 JSON
├── position_json       string   必填   持仓 JSON
├── chart_images        array    必填   4 个文件引用对象（local_file）
├── chart_labels        string   必填   '["15m","1h","4h","1d"]'
├── risk_profile        string   可选   balanced（默认）
└── max_risk_pct        number   可选   2（默认）

files[]                 array    可选   部分版本必填，variable=chart_images

response_mode           string   必填   blocking | streaming
user                    string   必填   与 upload 一致的用户标识
```

---

## 十一、相关文件

| 文件 | 用途 |
|------|------|
| `schemas/workflow_input.schema.json` | 工作流 inputs JSON Schema |
| `api-examples/sample_kline.json` | K 线样例 |
| `api-examples/sample_position.json` | 持仓样例 |
| `api-examples/dify_client.py` | 后端封装（upload + run） |
| `BACKEND_INTEGRATION.md` | 后端传图详细说明 |
| `SETUP.md` | Dify 画布搭建步骤 |
