# Dify 工作流 — 输入参数、示例与脚本（最终版）

## 设计结论

| 项 | 方案 |
|----|------|
| 图表输入 | `chart_images` File List，4 张图一个参数 |
| 周期标注 | **固定数组顺序**，无需 `chart_labels` |
| 图片传参 | 本地部署用 **`local_file`**（先 upload 再引用） |
| 输出 | `decision_json` 结构化建议，非自动下单 |

### `chart_images` 固定顺序

```
[0] = 15m    建议文件名 xau_15m.png
[1] = 1h     建议文件名 xau_1h.png
[2] = 4h     建议文件名 xau_4h.png
[3] = 1d     建议文件名 xau_1d.png
```

---

## 一、输入参数（5 个）

| 变量 | Dify 类型 | API 类型 | 必填 | 默认 | 说明 |
|------|-----------|----------|------|------|------|
| `kline_json` | 文本 Text | string | ✅ | - | 多周期 K 线 JSON 字符串 |
| `position_json` | 文本 Text | string | ✅ | - | 持仓 JSON 字符串 |
| `chart_images` | 文件列表 File List | array[4] | ✅ | - | 4 张截图文件引用 |
| `risk_profile` | 下拉 Select | string | ❌ | `balanced` | conservative / balanced / aggressive |
| `max_risk_pct` | 数字 Number | number | ❌ | `2` | 单笔最大风险 % |

---

## 二、`kline_json` 示例

**API 中必须是字符串**（整段 JSON 压缩为一行）。

文件样例：`api-examples/sample_kline.json`

```json
{
  "symbol": "XAUUSD",
  "source": "tradingview",
  "timestamp": "2026-07-10T05:00:00Z",
  "timeframes": {
    "15m": {
      "count": 3,
      "bars": [
        {"t": 1720612200, "o": 2355.8, "h": 2357.0, "l": 2354.5, "c": 2356.5, "v": 10100},
        {"t": 1720613100, "o": 2356.5, "h": 2358.2, "l": 2355.8, "c": 2357.8, "v": 11800},
        {"t": 1720614000, "o": 2357.8, "h": 2359.0, "l": 2356.5, "c": 2358.5, "v": 10500}
      ]
    },
    "1h": {
      "count": 3,
      "bars": [
        {"t": 1720598400, "o": 2358.8, "h": 2361.0, "l": 2356.0, "c": 2359.5, "v": 40100},
        {"t": 1720602000, "o": 2359.5, "h": 2362.0, "l": 2357.0, "c": 2360.8, "v": 41500},
        {"t": 1720609200, "o": 2361.5, "h": 2364.0, "l": 2359.0, "c": 2362.5, "v": 43500}
      ]
    },
    "4h": {
      "count": 3,
      "bars": [
        {"t": 1720483200, "o": 2392.0, "h": 2400.0, "l": 2385.0, "c": 2395.0, "v": 182000},
        {"t": 1720497600, "o": 2395.0, "h": 2405.0, "l": 2388.0, "c": 2400.0, "v": 185000},
        {"t": 1720512000, "o": 2400.0, "h": 2408.0, "l": 2395.0, "c": 2405.0, "v": 188000}
      ]
    },
    "1d": {
      "count": 3,
      "bars": [
        {"t": 1720656000, "o": 2505.0, "h": 2520.0, "l": 2500.0, "c": 2515.0, "v": 1040000},
        {"t": 1720742400, "o": 2515.0, "h": 2530.0, "l": 2510.0, "c": 2525.0, "v": 1050000},
        {"t": 1720828800, "o": 2525.0, "h": 2540.0, "l": 2520.0, "c": 2535.0, "v": 1060000}
      ]
    }
  }
}
```

---

## 三、`position_json` 示例

文件样例：`api-examples/sample_position.json`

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

空仓：

```json
{
  "account": {"balance": 10000, "equity": 10000, "margin_used": 0, "free_margin": 10000, "currency": "USD"},
  "positions": [],
  "pending_orders": []
}
```

---

## 四、`chart_images` 示例

### 步骤 1：上传（每张图一次）

```bash
curl -s -X POST "http://localhost/v1/files/upload" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -F "file=@./charts/xau_15m.png;type=image/png" \
  -F "user=gold-trader-001"
# => {"id": "a1111111-1111-1111-1111-111111111111", ...}
```

对 1h / 4h / 1d 重复，得到 4 个 `id`。

### 步骤 2：传入工作流

```json
"chart_images": [
  {"type": "image", "transfer_method": "local_file", "upload_file_id": "a1111111-1111-1111-1111-111111111111"},
  {"type": "image", "transfer_method": "local_file", "upload_file_id": "b2222222-2222-2222-2222-222222222222"},
  {"type": "image", "transfer_method": "local_file", "upload_file_id": "c3333333-3333-3333-3333-333333333333"},
  {"type": "image", "transfer_method": "local_file", "upload_file_id": "d4444444-4444-4444-4444-444444444444"}
]
```

---

## 五、API 完整请求体示例

```json
{
  "inputs": {
    "kline_json": "{\"symbol\":\"XAUUSD\",\"source\":\"tradingview\",\"timestamp\":\"2026-07-10T05:00:00Z\",\"timeframes\":{\"15m\":{\"count\":1,\"bars\":[{\"t\":1720613100,\"o\":2356.5,\"h\":2358.2,\"l\":2355.8,\"c\":2357.8,\"v\":11800}]},\"1h\":{\"count\":1,\"bars\":[{\"t\":1720609200,\"o\":2361.5,\"h\":2364.0,\"l\":2359.0,\"c\":2362.5,\"v\":43500}]},\"4h\":{\"count\":1,\"bars\":[{\"t\":1720512000,\"o\":2400.0,\"h\":2408.0,\"l\":2395.0,\"c\":2405.0,\"v\":188000}]},\"1d\":{\"count\":1,\"bars\":[{\"t\":1720828800,\"o\":2525.0,\"h\":2540.0,\"l\":2520.0,\"c\":2535.0,\"v\":1060000}]}}}",
    "position_json": "{\"account\":{\"balance\":10000,\"equity\":10070,\"margin_used\":234.0,\"free_margin\":9836.0,\"currency\":\"USD\"},\"positions\":[{\"ticket\":\"10001\",\"symbol\":\"XAUUSD\",\"side\":\"BUY\",\"lots\":0.1,\"open_price\":2340.0,\"current_price\":2357.8,\"sl\":2335.0,\"tp\":2370.0,\"profit\":178.0,\"open_time\":\"2026-07-10T02:00:00Z\"}],\"pending_orders\":[]}",
    "chart_images": [
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_15M"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1H"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_4H"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "ID_1D"}
    ],
    "risk_profile": "balanced",
    "max_risk_pct": 2
  },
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

> 旧版 Dify 若不需要 `files` 顶层数组，脚本加 `--no-files-array`。

---

## 六、Dify 控制台手动输入

| 字段 | 填写内容 |
|------|----------|
| `kline_json` | 粘贴 `sample_kline.json` |
| `position_json` | 粘贴 `sample_position.json` |
| `chart_images` | 按 **15m → 1h → 4h → 1d** 顺序选 4 张图 |
| `risk_profile` | `balanced` |
| `max_risk_pct` | `2` |

---

## 七、输出 `decision_json`

```json
{
  "decision": {
    "direction": "LONG",
    "confidence": 0.72,
    "recommended_action": "HOLD",
    "order_type_suggestion": "NONE"
  },
  "levels": {
    "entry_zone": [2355.0, 2358.0],
    "stop_loss": 2348.0,
    "take_profit": [2370.0, 2385.0],
    "invalidation_level": 2345.0
  },
  "position_sizing": {
    "suggested_lots": 0.05,
    "risk_amount": 200,
    "risk_percent": 2.0
  },
  "analysis": {
    "timeframe_summary": {"15m": "bullish", "1h": "bullish", "4h": "bullish", "1d": "bullish"},
    "confluence_score": 0.72,
    "key_reasons": ["4H 上升趋势", "15M 回踩支撑"],
    "conflicts": [],
    "chart_patterns": ["上升三角形"]
  },
  "risk_warnings": ["已有同向持仓，不建议加仓"],
  "human_readable_summary": "黄金维持多头结构，建议持有现有多单，止损上移至 2348。"
}
```

---

## 八、脚本清单

所有脚本在 `dify/api-examples/` 目录。

### 安装依赖

```bash
cd dify/api-examples
pip install -r requirements.txt
export DIFY_BASE_URL=http://localhost
export DIFY_API_KEY=app-xxxxxxxx
export DIFY_USER_ID=gold-trader-001
```

### 脚本 1：`analyze_gold.py`（推荐，后端集成入口）

```bash
python analyze_gold.py \
  --chart-15m ./charts/xau_15m.png \
  --chart-1h  ./charts/xau_1h.png \
  --chart-4h  ./charts/xau_4h.png \
  --chart-1d  ./charts/xau_1d.png \
  --output ./result.json
```

### 脚本 2：`run_workflow.py`（命令行，按顺序传 4 图）

```bash
python run_workflow.py \
  --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png

# 只打印请求体，不实际调用
python run_workflow.py --dry-run \
  --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png
```

### 脚本 3：`run_workflow.sh`（bash / curl）

```bash
chmod +x run_workflow.sh
./run_workflow.sh \
  ./charts/xau_15m.png \
  ./charts/xau_1h.png \
  ./charts/xau_4h.png \
  ./charts/xau_1d.png
```

### 脚本 4：`dify_client.py`（Python 库，嵌入你的后端）

```python
from dify_client import DifyWorkflowClient

client = DifyWorkflowClient(
    base_url="http://localhost",
    api_key="app-xxxxxxxx",
    user_id="gold-trader-001",
)

result = client.run_gold_analysis(
    kline=kline_dict,       # dict，内部会 json.dumps
    position=position_dict,
    chart_images={
        "15m": open("xau_15m.png", "rb").read(),
        "1h":  open("xau_1h.png", "rb").read(),
        "4h":  open("xau_4h.png", "rb").read(),
        "1d":  open("xau_1d.png", "rb").read(),
    },
    risk_profile="balanced",
    max_risk_pct=2.0,
)

print(result["decision"]["decision"]["direction"])   # LONG / SHORT / NEUTRAL
print(result["decision"]["human_readable_summary"])
```

---

## 九、参数速查树

```
POST /v1/workflows/run
├── inputs
│   ├── kline_json       string   必填
│   ├── position_json    string   必填
│   ├── chart_images     array    必填  [0]=15m [1]=1h [2]=4h [3]=1d
│   ├── risk_profile     string   可选  balanced
│   └── max_risk_pct     number   可选  2
├── files[]              array    可选  新版 Dify 建议带上
├── response_mode        string   必填  blocking
└── user                 string   必填  与 upload 一致
```

---

## 十、相关文档

| 文件 | 说明 |
|------|------|
| `SETUP.md` | Dify 画布节点搭建 |
| `BACKEND_INTEGRATION.md` | 后端传图原理 |
| `schemas/workflow_input.schema.json` | JSON Schema |
| `api-examples/sample_kline.json` | 完整 K 线样例 |
| `api-examples/sample_position.json` | 完整持仓样例 |
