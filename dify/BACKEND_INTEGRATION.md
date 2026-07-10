# 后端如何把图片传给 Dify LLM

Dify Workflow **不能**在 `inputs` 里直接塞 base64 图片字节让 Vision LLM 使用。  
标准做法是：**先把图片注册到 Dify 文件系统**，再在运行工作流时传 **文件引用对象**。

```
你的后端                         Dify
  │                               │
  ├─ POST /v1/files/upload ──────►│ 存储图片，返回 upload_file_id
  │                               │
  ├─ POST /v1/workflows/run ─────►│ Start.chart_images 接收引用
  │     inputs.chart_images       │
  │                               ├─► 03_Vision_All 节点读取图片
  │                               └─► Vision LLM 分析
```

---

## 一、两种传图方式

| 方式 | 适用场景 | `transfer_method` |
|------|----------|-------------------|
| **本地上传（推荐）** | 图片在内存/磁盘，或 TradingView 截图服务 | `local_file` |
| **URL 引用** | 图片已在公网可访问的 OSS/CDN | `remote_url` |

本地部署时，若图片 URL 是 `http://127.0.0.1/...`，Dify 容器往往访问不到，**优先用 `local_file`**。

---

## 二、方式 1：本地上传（local_file）⭐

### 步骤 1：上传每张图

```http
POST /v1/files/upload
Authorization: Bearer app-xxxxxxxx
Content-Type: multipart/form-data

file=<二进制图片>
user=gold-trader-001
```

响应（201）：

```json
{
  "id": "a1111111-1111-1111-1111-111111111111",
  "name": "xau_15m.png",
  "size": 245760,
  "extension": "png",
  "mime_type": "image/png",
  "created_by": "...",
  "created_at": 1720598400
}
```

记下 `id`，即 `upload_file_id`。

**要点：**
- `user` 必须与后续 `workflows/run` 的 `user` **一致**
- 使用 **Workflow 应用的 API Key**（不是 Dataset Key）
- 支持格式：`png` / `jpg` / `jpeg` / `webp` / `gif`

### 步骤 2：运行工作流，传入 `chart_images`

```http
POST /v1/workflows/run
Authorization: Bearer app-xxxxxxxx
Content-Type: application/json
```

```json
{
  "inputs": {
    "kline_json": "{...}",
    "position_json": "{...}",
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
    ],
    "chart_labels": "[\"15m\",\"1h\",\"4h\",\"1d\"]",
    "risk_profile": "balanced",
    "max_risk_pct": 2
  },
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
```

**数组顺序 = 周期顺序：** 15m → 1h → 4h → 1d

### 步骤 3（部分 Dify 版本需要）：顶层 `files` 数组

较新的自托管版本（如 1.x）可能还要求顶层 `files` 与 `inputs` **同时**声明：

```json
{
  "inputs": {
    "chart_images": [
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "id-15m"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "id-1h"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "id-4h"},
      {"type": "image", "transfer_method": "local_file", "upload_file_id": "id-1d"}
    ]
  },
  "files": [
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "id-15m"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "id-1h"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "id-4h"},
    {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "id-1d"}
  ],
  "response_mode": "blocking",
  "user": "gold-trader-001"
}
```

`variable` 必须与 Start 节点变量名 `chart_images` 完全一致。  
若只传 `inputs` 报 `transfer_method is required`，加上 `files` 数组即可。

---

## 三、方式 2：URL 引用（remote_url）

图片已在公网（如 `https://cdn.example.com/charts/xau_15m.png`），可跳过 upload：

```json
{
  "chart_images": [
    {
      "type": "image",
      "transfer_method": "remote_url",
      "url": "https://cdn.example.com/charts/xau_15m.png"
    },
    {
      "type": "image",
      "transfer_method": "remote_url",
      "url": "https://cdn.example.com/charts/xau_1h.png"
    }
  ]
}
```

**注意：** Dify 服务端会主动拉取 URL。本地 MinIO/内网地址需确保 Dify 容器网络可达。

---

## 四、Dify 内部如何把图交给 LLM

这是工作流画布上的配置，不是后端代码：

1. **Start 节点** 声明 `chart_images`（File List）
2. **03_Vision_All（LLM 节点）** → 视觉区域 → 绑定 `开始.chart_images`
3. 后端 `workflows/run` 传入的 `chart_images` 注入 Start 变量
4. Vision LLM 节点自动把列表中全部图片送入多模态模型

后端只需保证 `inputs.chart_images` 格式正确，**不需要**直接调用 LLM API。

---

## 五、Python 后端完整示例

见 `api-examples/dify_client.py`：

```python
from dify_client import DifyWorkflowClient

client = DifyWorkflowClient(
    base_url="http://localhost",
    api_key="app-xxxxxxxx",
    user_id="gold-trader-001",
)

# 图片可以是路径、bytes、或 (filename, bytes)
images = {
    "15m": open("xau_15m.png", "rb").read(),
    "1h": open("xau_1h.png", "rb").read(),
    "4h": open("xau_4h.png", "rb").read(),
    "1d": open("xau_1d.png", "rb").read(),
}

result = client.run_gold_analysis(
    kline=kline_dict,
    position=position_dict,
    chart_images=images,  # 按 15m/1h/4h/1d 顺序上传并调用
)

decision = result["decision"]
```

---

## 六、从 TradingView 截图服务的典型链路

```
TradingView / Playwright 截图服务
        │ 生成 4 张 PNG bytes
        ▼
你的 Java/Python/Go 后端
        │ 1. POST /v1/files/upload × 4
        │ 2. POST /v1/workflows/run
        ▼
Dify 黄金交易工作流
        │ Vision LLM 读图 + 数值分析
        ▼
返回 decision_json → 推送 Telegram / 写入数据库
```

建议后端封装一个服务方法：

```python
def analyze_gold(kline: dict, position: dict, charts: list[bytes]) -> dict:
    assert len(charts) == 4
    client = DifyWorkflowClient(...)
    return client.run_gold_analysis(kline, position, {
        "15m": charts[0], "1h": charts[1], "4h": charts[2], "1d": charts[3],
    })
```

---

## 七、常见错误

| 错误 | 原因 | 处理 |
|------|------|------|
| `transfer_method is required` | 缺少字段或新版需 `files` 数组 | 补全三字段；加顶层 `files` |
| `upload_file_id not found` | file_id 过期或 user 不一致 | 上传后立即调用；统一 `user` |
| Vision 节点无图 | 工作流未绑定 `chart_images` | 检查 LLM 节点视觉变量 |
| 400 invalid file type | MIME 不对 | upload 时指定 `image/png` |
| Dify 拉不到 remote_url | 内网 URL | 改用 `local_file` 上传 |
| 图片顺序错乱 | 数组顺序与 labels 不一致 | 固定 15m→1h→4h→1d |

---

## 八、REST 接口设计建议（你的后端对外）

```http
POST /api/v1/gold/analyze
Content-Type: multipart/form-data

kline_json: {...}
position_json: {...}
chart_15m: <file>
chart_1h: <file>
chart_4h: <file>
chart_1d: <file>
```

后端 Handler 逻辑：

1. 接收 multipart 中 4 张图 + 2 个 JSON 字段
2. 依次 `upload_file` 到 Dify
3. 组装 `chart_images` 数组调用 `workflows/run`
4. 解析 `decision_json` 返回给前端

不必把图片存你自己数据库（除非要审计），Dify 会暂存文件；若需留存，上传前自行备份到 OSS。
