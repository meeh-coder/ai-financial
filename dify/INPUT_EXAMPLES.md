# 用户输入完整示例

本文说明在 **Dify 控制台手动运行** 和 **API 调用** 时，每个输入字段应填什么、怎么填。

---

## 一、输入字段总览

### 方案 1：四图分开（原始方案）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `kline_json` | 文本 | 是 | 多周期 OHLCV JSON **字符串** |
| `position_json` | 文本 | 是 | 账户持仓 JSON **字符串** |
| `chart_15m` | 文件 | 是 | 15 分钟截图 |
| `chart_1h` | 文件 | 是 | 1 小时截图 |
| `chart_4h` | 文件 | 是 | 4 小时截图 |
| `chart_1d` | 文件 | 是 | 日线截图 |
| `risk_profile` | 下拉 | 否 | `conservative` / `balanced` / `aggressive` |
| `max_risk_pct` | 数字 | 否 | 默认 `2` |

### 方案 2：图表合并（推荐）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `kline_json` | 文本 | 是 | 同上 |
| `position_json` | 文本 | 是 | 同上 |
| `chart_images` | **文件列表** | 是 | 一次上传 4 张图 |
| `chart_labels` | 文本 | 是 | `["15m","1h","4h","1d"]` |
| `risk_profile` | 下拉 | 否 | 同上 |
| `max_risk_pct` | 数字 | 否 | 同上 |

### 方案 3：单张拼图（最简）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `kline_json` | 文本 | 是 | 同上 |
| `position_json` | 文本 | 是 | 同上 |
| `chart_combined` | 文件 | 是 | 2×2 四宫格拼图，每格标注周期 |
| `risk_profile` | 下拉 | 否 | 同上 |
| `max_risk_pct` | 数字 | 否 | 同上 |

---

## 二、控制台手动输入 — 完整示例

### 2.1 `kline_json`（直接复制粘贴）

> 生产环境每个周期建议 ≥ 20 根 K 线。完整样例见 `api-examples/sample_kline.json`。

```json
{
  "symbol": "XAUUSD",
  "source": "tradingview",
  "timestamp": "2026-07-10T05:00:00Z",
  "timeframes": {
    "15m": {
      "count": 30,
      "bars": [
        {"t": 1720608600, "o": 2357.5, "h": 2358.5, "l": 2356.0, "c": 2357.0, "v": 10900},
        {"t": 1720609500, "o": 2357.0, "h": 2358.0, "l": 2355.8, "c": 2356.5, "v": 9700},
        {"t": 1720610400, "o": 2356.5, "h": 2357.8, "l": 2355.0, "c": 2356.2, "v": 8900},
        {"t": 1720611300, "o": 2356.2, "h": 2357.5, "l": 2354.8, "c": 2355.8, "v": 9200},
        {"t": 1720612200, "o": 2355.8, "h": 2357.0, "l": 2354.5, "c": 2356.5, "v": 10100},
        {"t": 1720613100, "o": 2356.5, "h": 2358.2, "l": 2355.8, "c": 2357.8, "v": 11800}
      ]
    },
    "1h": {
      "count": 6,
      "bars": [
        {"t": 1720587600, "o": 2358.0, "h": 2360.0, "l": 2354.0, "c": 2356.5, "v": 40500},
        {"t": 1720591200, "o": 2356.5, "h": 2359.0, "l": 2353.0, "c": 2357.5, "v": 41800},
        {"t": 1720594800, "o": 2357.5, "h": 2360.0, "l": 2355.0, "c": 2358.8, "v": 39200},
        {"t": 1720598400, "o": 2358.8, "h": 2361.0, "l": 2356.0, "c": 2359.5, "v": 40100},
        {"t": 1720602000, "o": 2359.5, "h": 2362.0, "l": 2357.0, "c": 2360.8, "v": 41500},
        {"t": 1720609200, "o": 2361.5, "h": 2364.0, "l": 2359.0, "c": 2362.5, "v": 43500}
      ]
    },
    "4h": {
      "count": 6,
      "bars": [
        {"t": 1720440000, "o": 2385.0, "h": 2392.0, "l": 2375.0, "c": 2388.0, "v": 181000},
        {"t": 1720454400, "o": 2388.0, "h": 2395.0, "l": 2378.0, "c": 2390.0, "v": 175000},
        {"t": 1720468800, "o": 2390.0, "h": 2398.0, "l": 2380.0, "c": 2392.0, "v": 179000},
        {"t": 1720483200, "o": 2392.0, "h": 2400.0, "l": 2385.0, "c": 2395.0, "v": 182000},
        {"t": 1720497600, "o": 2395.0, "h": 2405.0, "l": 2388.0, "c": 2400.0, "v": 185000},
        {"t": 1720512000, "o": 2400.0, "h": 2408.0, "l": 2395.0, "c": 2405.0, "v": 188000}
      ]
    },
    "1d": {
      "count": 6,
      "bars": [
        {"t": 1720396800, "o": 2475.0, "h": 2490.0, "l": 2470.0, "c": 2485.0, "v": 1010000},
        {"t": 1720483200, "o": 2485.0, "h": 2500.0, "l": 2480.0, "c": 2495.0, "v": 1020000},
        {"t": 1720569600, "o": 2495.0, "h": 2510.0, "l": 2490.0, "c": 2505.0, "v": 1030000},
        {"t": 1720656000, "o": 2505.0, "h": 2520.0, "l": 2500.0, "c": 2515.0, "v": 1040000},
        {"t": 1720742400, "o": 2515.0, "h": 2530.0, "l": 2510.0, "c": 2525.0, "v": 1050000},
        {"t": 1720828800, "o": 2525.0, "h": 2540.0, "l": 2520.0, "c": 2535.0, "v": 1060000}
      ]
    }
  }
}
```

**注意：**
- 粘贴时保持**一整行或标准 JSON**，不要有多余注释
- `count` 必须等于 `bars` 数组长度
- `t` 为 Unix 秒级时间戳
- 测试时每个周期至少 6 根，正式运行建议 ≥ 20 根

---

### 2.2 `position_json`（直接复制粘贴）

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

**空仓示例：**

```json
{
  "account": {
    "balance": 10000,
    "equity": 10000,
    "margin_used": 0,
    "free_margin": 10000,
    "currency": "USD"
  },
  "positions": [],
  "pending_orders": []
}
```

---

### 2.3 截图字段

#### 方案 1：四图分开

| 字段 | 操作 |
|------|------|
| `chart_15m` | 点击上传 → 选 `xau_15m.png` |
| `chart_1h` | 点击上传 → 选 `xau_1h.png` |
| `chart_4h` | 点击上传 → 选 `xau_4h.png` |
| `chart_1d` | 点击上传 → 选 `xau_1d.png` |

**截图要求：**
- 来源：TradingView，品种 XAUUSD
- 必须包含：K 线主图 + 成交量副图
- 建议分辨率：1920×1080 或 TradingView 默认
- 格式：PNG / JPG
- 文件名建议：`xau_15m.png`、`xau_1h.png`（便于自动化识别）

#### 方案 2：合并为 File List

| 字段 | 操作 |
|------|------|
| `chart_images` | 一次选择 4 张图上传 |
| `chart_labels` | 粘贴：`["15m","1h","4h","1d"]` |

**上传顺序必须固定：**

```
第 1 张 → 15m
第 2 张 → 1h
第 3 张 → 4h
第 4 张 → 1d
```

#### 方案 3：单张拼图

| 字段 | 操作 |
|------|------|
| `chart_combined` | 上传一张 2×2 四宫格图 |

拼图示意：

```
┌─────────────┬─────────────┐
│   15m       │    1h       │
│  (含成交量)  │  (含成交量)  │
├─────────────┼─────────────┤
│   4h        │    1d       │
│  (含成交量)  │  (含成交量)  │
└─────────────┴─────────────┘
```

---

### 2.4 风控参数

| 字段 | 示例值 | 含义 |
|------|--------|------|
| `risk_profile` | `balanced` | 保守=0.5×风险，中性=1×，激进=1.5× |
| `max_risk_pct` | `2` | 单笔最大亏损占净值 2% |

---

## 三、API 调用 — 完整流程

### 步骤 1：上传 4 张截图

```bash
# 15m
curl -s -X POST "http://localhost/v1/files/upload" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -F "file=@./charts/xau_15m.png" \
  -F "user=gold-trader-001"
# 返回: {"id": "a1111111-1111-1111-1111-111111111111", ...}

# 同理上传 1h / 4h / 1d，记下各自 id
```

### 步骤 2A：四图分开调用

完整请求见 `api-examples/complete_workflow_input.json`。

```bash
curl -X POST "http://localhost/v1/workflows/run" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{
  "inputs": {
    "kline_json": "{\"symbol\":\"XAUUSD\",\"source\":\"tradingview\",\"timestamp\":\"2026-07-10T05:00:00Z\",\"timeframes\":{\"15m\":{\"count\":2,\"bars\":[{\"t\":1720612200,\"o\":2355.8,\"h\":2357.0,\"l\":2354.5,\"c\":2356.5,\"v\":10100},{\"t\":1720613100,\"o\":2356.5,\"h\":2358.2,\"l\":2355.8,\"c\":2357.8,\"v\":11800}]},\"1h\":{\"count\":2,\"bars\":[{\"t\":1720605600,\"o\":2360.8,\"h\":2363.0,\"l\":2358.0,\"c\":2361.5,\"v\":42800},{\"t\":1720609200,\"o\":2361.5,\"h\":2364.0,\"l\":2359.0,\"c\":2362.5,\"v\":43500}]},\"4h\":{\"count\":2,\"bars\":[{\"t\":1720483200,\"o\":2392.0,\"h\":2400.0,\"l\":2385.0,\"c\":2395.0,\"v\":182000},{\"t\":1720497600,\"o\":2395.0,\"h\":2405.0,\"l\":2388.0,\"c\":2400.0,\"v\":185000}]},\"1d\":{\"count\":2,\"bars\":[{\"t\":1720656000,\"o\":2505.0,\"h\":2520.0,\"l\":2500.0,\"c\":2515.0,\"v\":1040000},{\"t\":1720742400,\"o\":2515.0,\"h\":2530.0,\"l\":2510.0,\"c\":2525.0,\"v\":1050000}]}}}",
    "position_json": "{\"account\":{\"balance\":10000,\"equity\":10070,\"margin_used\":234.0,\"free_margin\":9836.0,\"currency\":\"USD\"},\"positions\":[{\"ticket\":\"10001\",\"symbol\":\"XAUUSD\",\"side\":\"BUY\",\"lots\":0.1,\"open_price\":2340.0,\"current_price\":2357.8,\"sl\":2335.0,\"tp\":2370.0,\"profit\":178.0,\"open_time\":\"2026-07-10T02:00:00Z\"}],\"pending_orders\":[]}",
    "chart_15m": {"type": "image", "transfer_method": "local_file", "upload_file_id": "a1111111-1111-1111-1111-111111111111"},
    "chart_1h":  {"type": "image", "transfer_method": "local_file", "upload_file_id": "b2222222-2222-2222-2222-222222222222"},
    "chart_4h":  {"type": "image", "transfer_method": "local_file", "upload_file_id": "c3333333-3333-3333-3333-333333333333"},
    "chart_1d":  {"type": "image", "transfer_method": "local_file", "upload_file_id": "d4444444-4444-4444-4444-444444444444"},
    "risk_profile": "balanced",
    "max_risk_pct": 2
  },
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
EOF
```

### 步骤 2B：合并 chart 参数调用

```bash
curl -X POST "http://localhost/v1/workflows/run" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -H "Content-Type: application/json" \
  -d @- <<'EOF'
{
  "inputs": {
    "kline_json": "...同上...",
    "position_json": "...同上...",
    "chart_images": [
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "a1111111-1111-1111-1111-111111111111"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "b2222222-2222-2222-2222-222222222222"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "c3333333-3333-3333-3333-333333333333"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "d4444444-4444-4444-4444-444444444444"}
    ],
    "chart_labels": "[\"15m\",\"1h\",\"4h\",\"1d\"]",
    "risk_profile": "balanced",
    "max_risk_pct": 2
  },
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
EOF
```

完整模板见 `api-examples/complete_workflow_input_merged.json`。

### 步骤 3：解析响应

```json
{
  "data": {
    "status": "succeeded",
    "outputs": {
      "decision_json": "{\"decision\":{\"direction\":\"LONG\",\"confidence\":0.72,...}}"
    }
  }
}
```

`decision_json` 是字符串，需二次 `JSON.parse()`。

---

## 四、chart 参数能否合并？

**可以。** 有三种做法，按推荐顺序：

| 方案 | Start 变量 | Vision 节点数 | 优点 | 缺点 |
|------|-----------|--------------|------|------|
| **A. File List** | `chart_images` + `chart_labels` | 1 个（传 4 图） | API/控制台都省事，保留分图精度 | 需保证上传顺序 |
| **B. 单张拼图** | `chart_combined` | 1 个（传 1 图） | 最简单，上传最快 | 小周期细节可能损失 |
| C. 四图分开 | `chart_15m` ~ `chart_1d` | 4 个并行 | 每周期 Prompt 最精细 | 变量多，API 繁琐 |

### 推荐：方案 A（File List）

**Start 节点改法：**
1. 删除 `chart_15m` / `chart_1h` / `chart_4h` / `chart_1d`
2. 新增 `chart_images`，类型选 **文件列表 File List**，限制：图片、最多 4 个
3. 新增 `chart_labels`，类型 Text，默认值 `["15m","1h","4h","1d"]`

**工作流改法：**
1. 删除 4 个独立 Vision 节点
2. 新建 1 个 Vision 节点 `03_Vision_All`
   - 视觉变量：引用 `chart_images`（Dify 会把列表中图片全部传给模型）
   - Prompt：用 `prompts/llm_vision_all_charts.txt`
   - 在 Prompt 里插入 `chart_labels` 说明顺序
3. 共振 Code 节点改用 `code-nodes/02_confluence_score_merged.py`
   - 输入：`vision_all_charts` ← Vision 节点 text
   - 输出：除 `confluence` 外，自动拆出 `vision_15m` ~ `vision_1d` 兼容后续节点

**拓扑简化后：**

```
Start → 01_校验 → IF → 02_数值分析 ──┐
                      → 03_Vision_All ─┴→ 07_共振(merged) → 08_风控 → 09_决策 → 10_合并 → End
```

### 方案 B：单张拼图

适合：手动测试、IM 里发一张图就能跑。

1. Start 只保留 `chart_combined`（单文件）
2. 一个 Vision 节点，Prompt 改为「这张图包含 2×2 四个周期...」
3. 共振节点仍用 `02_confluence_score_merged.py`

---

## 五、Python 脚本一键调用

```bash
export DIFY_BASE_URL=http://localhost
export DIFY_API_KEY=app-xxxxxxxx

# 四图分开
python api-examples/run_workflow.py \
  --mode separate \
  --chart-15m ./charts/xau_15m.png \
  --chart-1h ./charts/xau_1h.png \
  --chart-4h ./charts/xau_4h.png \
  --chart-1d ./charts/xau_1d.png

# 合并 File List
python api-examples/run_workflow.py \
  --mode merged \
  --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png
```

---

## 六、常见错误

| 现象 | 原因 | 处理 |
|------|------|------|
| `validation_ok=false` | K 线周期不全或不足 20 根 | 补全 timeframes |
| Vision 报 non-image | File List 混入了非图片 | 限制文件类型为 image |
| 周期识别错乱 | 上传顺序与 labels 不一致 | 固定顺序或按文件名 `xau_15m.png` |
| API 400 | `kline_json` 没转义 | 用 `json.dumps()` 转成字符串 |
| file_id 失效 | 上传后太久才调用 | 重新 upload |
