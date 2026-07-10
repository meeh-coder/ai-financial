# 用户输入完整示例（方案 A：File List）

> **最终版参数规范见 [WORKFLOW_INPUTS.md](WORKFLOW_INPUTS.md)**（推荐以此为准）

工作流使用 **`chart_images` + `chart_labels`**，图片通过 **`local_file` 先上传再引用**。

---

## 一、输入字段

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `kline_json` | 文本 | 是 | - | 多周期 OHLCV JSON 字符串 |
| `position_json` | 文本 | 是 | - | 账户持仓 JSON 字符串 |
| `chart_images` | **文件列表** | 是 | - | 4 张截图，顺序见下 |
| `chart_labels` | 文本 | 是 | `["15m","1h","4h","1d"]` | 与图片顺序一一对应 |
| `risk_profile` | 下拉 | 否 | `balanced` | conservative / balanced / aggressive |
| `max_risk_pct` | 数字 | 否 | `2` | 单笔最大风险 % |

### 上传顺序（固定）

| 数组下标 | 周期 | 建议文件名 |
|----------|------|------------|
| 第 1 张 | 15m | `xau_15m.png` |
| 第 2 张 | 1h | `xau_1h.png` |
| 第 3 张 | 4h | `xau_4h.png` |
| 第 4 张 | 1d | `xau_1d.png` |

每张图须含 **K 线主图 + 成交量副图**。

---

## 二、控制台手动输入示例

### `kline_json`

完整样例见 `api-examples/sample_kline.json`。测试可粘贴：

```json
{
  "symbol": "XAUUSD",
  "source": "tradingview",
  "timestamp": "2026-07-10T05:00:00Z",
  "timeframes": {
    "15m": {"count": 6, "bars": [
      {"t": 1720610400, "o": 2356.5, "h": 2357.8, "l": 2355.0, "c": 2356.2, "v": 8900},
      {"t": 1720611300, "o": 2356.2, "h": 2357.5, "l": 2354.8, "c": 2355.8, "v": 9200},
      {"t": 1720612200, "o": 2355.8, "h": 2357.0, "l": 2354.5, "c": 2356.5, "v": 10100},
      {"t": 1720613100, "o": 2356.5, "h": 2358.2, "l": 2355.8, "c": 2357.8, "v": 11800},
      {"t": 1720614000, "o": 2357.8, "h": 2359.0, "l": 2356.5, "c": 2358.5, "v": 10500},
      {"t": 1720614900, "o": 2358.5, "h": 2360.0, "l": 2357.0, "c": 2359.2, "v": 11200}
    ]},
    "1h": {"count": 6, "bars": [
      {"t": 1720591200, "o": 2356.5, "h": 2359.0, "l": 2353.0, "c": 2357.5, "v": 41800},
      {"t": 1720594800, "o": 2357.5, "h": 2360.0, "l": 2355.0, "c": 2358.8, "v": 39200},
      {"t": 1720598400, "o": 2358.8, "h": 2361.0, "l": 2356.0, "c": 2359.5, "v": 40100},
      {"t": 1720602000, "o": 2359.5, "h": 2362.0, "l": 2357.0, "c": 2360.8, "v": 41500},
      {"t": 1720605600, "o": 2360.8, "h": 2363.0, "l": 2358.0, "c": 2361.5, "v": 42800},
      {"t": 1720609200, "o": 2361.5, "h": 2364.0, "l": 2359.0, "c": 2362.5, "v": 43500}
    ]},
    "4h": {"count": 6, "bars": [
      {"t": 1720440000, "o": 2385.0, "h": 2392.0, "l": 2375.0, "c": 2388.0, "v": 181000},
      {"t": 1720454400, "o": 2388.0, "h": 2395.0, "l": 2378.0, "c": 2390.0, "v": 175000},
      {"t": 1720468800, "o": 2390.0, "h": 2398.0, "l": 2380.0, "c": 2392.0, "v": 179000},
      {"t": 1720483200, "o": 2392.0, "h": 2400.0, "l": 2385.0, "c": 2395.0, "v": 182000},
      {"t": 1720497600, "o": 2395.0, "h": 2405.0, "l": 2388.0, "c": 2400.0, "v": 185000},
      {"t": 1720512000, "o": 2400.0, "h": 2408.0, "l": 2395.0, "c": 2405.0, "v": 188000}
    ]},
    "1d": {"count": 6, "bars": [
      {"t": 1720483200, "o": 2485.0, "h": 2500.0, "l": 2480.0, "c": 2495.0, "v": 1020000},
      {"t": 1720569600, "o": 2495.0, "h": 2510.0, "l": 2490.0, "c": 2505.0, "v": 1030000},
      {"t": 1720656000, "o": 2505.0, "h": 2520.0, "l": 2500.0, "c": 2515.0, "v": 1040000},
      {"t": 1720742400, "o": 2515.0, "h": 2530.0, "l": 2510.0, "c": 2525.0, "v": 1050000},
      {"t": 1720828800, "o": 2525.0, "h": 2540.0, "l": 2520.0, "c": 2535.0, "v": 1060000},
      {"t": 1720915200, "o": 2535.0, "h": 2550.0, "l": 2530.0, "c": 2545.0, "v": 1070000}
    ]}
  }
}
```

> 正式环境每周期 ≥ 20 根 K 线。

### `position_json`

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

### `chart_images`

在 Dify 运行界面，点击 `chart_images` → **一次选择 4 张图**：

1. `xau_15m.png`
2. `xau_1h.png`
3. `xau_4h.png`
4. `xau_1d.png`

### `chart_labels`

```
["15m","1h","4h","1d"]
```

### 风控

- `risk_profile`：`balanced`
- `max_risk_pct`：`2`

---

## 三、API 完整请求

### 1. 上传图片（按顺序）

```bash
IDS=()
for tf in 15m 1h 4h 1d; do
  id=$(curl -s -X POST "http://localhost/v1/files/upload" \
    -H "Authorization: Bearer app-xxxxxxxx" \
    -F "file=@./charts/xau_${tf}.png" \
    -F "user=gold-trader-001" | jq -r .id)
  IDS+=("$id")
  echo "$tf -> $id"
done
```

### 2. 调用工作流

```json
{
  "inputs": {
    "kline_json": "{\"symbol\":\"XAUUSD\",\"source\":\"tradingview\",\"timestamp\":\"2026-07-10T05:00:00Z\",\"timeframes\":{...}}",
    "position_json": "{\"account\":{\"balance\":10000,\"equity\":10070,\"margin_used\":234.0,\"free_margin\":9836.0,\"currency\":\"USD\"},\"positions\":[{\"ticket\":\"10001\",\"symbol\":\"XAUUSD\",\"side\":\"BUY\",\"lots\":0.1,\"open_price\":2340.0,\"current_price\":2357.8,\"sl\":2335.0,\"tp\":2370.0,\"profit\":178.0,\"open_time\":\"2026-07-10T02:00:00Z\"}],\"pending_orders\":[]}",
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

### 3. 一键脚本

```bash
export DIFY_API_KEY=app-xxxxxxxx
python dify/api-examples/run_workflow.py \
  --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png
```

---

## 四、常见错误

| 现象 | 原因 | 处理 |
|------|------|------|
| 周期分析对错 | 上传顺序与 labels 不一致 | 固定 15m→1h→4h→1d |
| Vision 无输出 | 未绑定 `chart_images` 到视觉变量 | 见 SETUP.md 第 6 步 |
| API 400 | `kline_json` 未转义为字符串 | 用 `json.dumps()` |
| 校验失败 | K 线不足 20 根/周期 | 用 `sample_kline.json` |
