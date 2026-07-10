# Dify 本地部署：黄金交易工作流搭建手册（方案 A：File List）

图表输入使用 **`chart_images`（文件列表）+ `chart_labels`**，一次上传 4 张 TradingView 截图，单个 Vision 节点完成四周期分析。

完整输入示例见 [INPUT_EXAMPLES.md](INPUT_EXAMPLES.md)。

## 目录结构

```
dify/
├── SETUP.md                 # 本文件
├── INPUT_EXAMPLES.md        # 用户输入完整示例
├── schemas/                 # JSON Schema
├── code-nodes/              # Code 节点脚本
├── prompts/                 # Prompt 模板
└── api-examples/            # 测试数据与 API 调用
```

---

## 第 0 步：确认本地 Dify 环境

### 0.1 服务检查

| 服务 | 作用 |
|------|------|
| `api` | 工作流 API |
| `worker` | Code 节点执行 |
| `sandbox` | Python 沙箱（Code 节点必需） |

版本建议 >= 0.15.x（支持 Workflow **File List** 输入）。

### 0.2 模型配置

| 用途 | 模型 |
|------|------|
| 数值分析、最终决策 | GPT-4o / Claude 3.5 Sonnet |
| 图表 Vision（一次 4 图） | GPT-4o / Claude 3.5 Sonnet（**必须 Vision**） |

### 0.3 文件上传

- 允许类型：`png`, `jpg`, `jpeg`, `webp`
- `chart_images` 固定 **4 张**，每张 < 2MB
- 自托管可在 `.env` 设置 `WORKFLOW_FILE_UPLOAD_LIMIT=10`

---

## 第 1 步：创建 Workflow 应用

工作室 → **创建应用** → **工作流 Workflow** → 命名 `黄金交易分析助手`

---

## 第 2 步：Start 节点（输入变量）

| 变量名 | 类型 | 必填 | 默认值 | 说明 |
|--------|------|------|--------|------|
| `kline_json` | 文本 Text | 是 | - | 多周期 OHLCV JSON 字符串 |
| `position_json` | 文本 Text | 是 | - | 账户持仓 JSON 字符串 |
| `chart_images` | **文件列表 File List** | 是 | - | 4 张 K 线截图，见下方顺序 |
| `chart_labels` | 文本 Text | 是 | `["15m","1h","4h","1d"]` | 与上传顺序一一对应 |
| `risk_profile` | 下拉 Select | 否 | `balanced` | `conservative` / `balanced` / `aggressive` |
| `max_risk_pct` | 数字 Number | 否 | `2` | 单笔最大风险 % |

### `chart_images` 配置细节

1. 类型选 **文件列表（File List）**，不要选「单文件」
2. 允许的文件类型：**图片 Image**
3. 数量限制：**最小 4，最大 4**（若 UI 只能设上限，在 Prompt 中强调必须 4 张）
4. 上传顺序固定：

```
第 1 张 = 15m
第 2 张 = 1h
第 3 张 = 4h
第 4 张 = 1d
```

5. 建议文件名：`xau_15m.png`, `xau_1h.png`, `xau_4h.png`, `xau_1d.png`

### `chart_labels` 默认值

```
["15m","1h","4h","1d"]
```

---

## 第 3 步：01_校验与预处理（Code）

- 脚本：`code-nodes/01_validate_and_preprocess.py`
- 输入：`kline_json` ← Start
- 输出：`validation_ok`, `validation_errors`, `preprocessed`

连线：`开始` → `01_校验与预处理`

---

## 第 4 步：IF/ELSE 校验闸门

- 条件：`01_校验与预处理.validation_ok` **是** `true`
- **False** → End，输出 `{"error":true,"validation_errors":[...]}`
- **True** → 继续

---

## 第 5 步：02_数值分析（LLM）

- Prompt：`prompts/llm_numeric_analysis.txt`
- 上下文变量：`{{#01_校验与预处理.preprocessed#}}`
- 温度 `0.1`，开启 JSON 模式
- 输出：`text`

连线：`IF(true)` → `02_数值分析`

---

## 第 6 步：03_Vision_All（LLM + Vision）⭐ 方案 A 核心

### 6.1 节点配置

| 项 | 值 |
|----|-----|
| 节点名 | `03_Vision_All` |
| 模型 | Vision 模型（GPT-4o 等） |
| Prompt | `prompts/llm_vision_all_charts.txt` |
| 温度 | `0.1` |
| JSON 模式 | 开启 |

### 6.2 视觉变量（关键）

在 LLM 节点 → **视觉 / Vision** 区域：

1. 点击「添加变量」
2. 选择 **开始** 节点的 `chart_images`（File List）
3. Dify 会将列表中 **全部 4 张图** 一次性传给模型

> 若你的 Dify 版本视觉区只能选单文件，改用 **迭代（Iteration）** 节点遍历 `chart_images`，每轮一张图调用 Vision，最后由 Code 节点合并——多数 0.15+ 版本支持 File List 直接传入 Vision。

### 6.3 Prompt 变量

将 Prompt 中的 `{{#开始.chart_labels#}}` 通过变量选择器（`/` 或 `{`）替换为：

```
开始.chart_labels
```

（英文界面为 `Start.chart_labels`，以你画布上 Start 节点实际名称为准。）

### 6.4 连线

`IF(true)` → `03_Vision_All`（与 `02_数值分析` **并行**）

---

## 第 7 步：04_共振评分（Code）

- 脚本：`code-nodes/02_confluence_score.py`
- 输入：

| 变量 | 来源 |
|------|------|
| `preprocessed` | `01_校验与预处理.preprocessed` |
| `numeric_analysis` | `02_数值分析.text` |
| `vision_all_charts` | `03_Vision_All.text` |

- 输出：`confluence`, `vision_15m`, `vision_1h`, `vision_4h`, `vision_1d`

### 汇聚两路并行

`02_数值分析` 和 `03_Vision_All` 都完成后 → `04_共振评分`

可用 **变量聚合器（Variable Aggregator）** 等待两路完成，或直接在画布上将两路连入同一节点。

---

## 第 8 步：05_风控闸门（Code）

- 脚本：`code-nodes/03_risk_gate.py`
- 输入：`position_json`, `confluence`, `max_risk_pct`, `risk_profile`（均来自 Start / 04）
- 输出：`risk_gate_passed`, `risk_context`, `suggested_lots`

---

## 第 9 步：06_最终决策（LLM）

- Prompt：`prompts/llm_final_decision.txt`
- 变量引用：

```
{{#04_共振评分.confluence#}}
{{#05_风控闸门.risk_context#}}
{{#开始.position_json#}}
{{#01_校验与预处理.preprocessed#}}
```

- 温度 `0.1`，JSON 模式

---

## 第 10 步：07_合并输出（Code）

- 脚本：`code-nodes/04_merge_output.py`
- 输入：`final_llm_text` ← `06_最终决策.text`，及 `risk_context`, `confluence`, `suggested_lots`, `preprocessed`
- 输出：`decision_json`

---

## 第 11 步：End 节点

| 输出名 | 值 |
|--------|-----|
| `decision_json` | `{{#07_合并输出.decision_json#}}` |

点击 **发布**。

---

## 完整拓扑（方案 A，共 7 步业务节点）

```
[开始]
  │  kline_json, position_json
  │  chart_images (×4), chart_labels
  ▼
[01_校验与预处理]
  ▼
[IF validation_ok]
  ├─ false → [End 错误]
  └─ true ─┬→ [02_数值分析] ────┐
           └→ [03_Vision_All] ──┴→ [04_共振评分]
                                    ▼
                              [05_风控闸门]
                                    ▼
                              [06_最终决策]
                                    ▼
                              [07_合并输出]
                                    ▼
                                 [End]
```

对比四图分开方案：少 3 个 Vision 节点，Start 少 3 个文件变量，API 调用更简洁。

---

## 控制台测试

1. `kline_json` ← 粘贴 `api-examples/sample_kline.json`
2. `position_json` ← 粘贴 `api-examples/sample_position.json`
3. `chart_images` ← **按顺序**上传 4 张图（15m → 1h → 4h → 1d）
4. `chart_labels` ← `["15m","1h","4h","1d"]`
5. `risk_profile` = `balanced`，`max_risk_pct` = `2`
6. 运行，检查 `decision_json`

---

## API 调用

### 上传 4 张图

```bash
for tf in 15m 1h 4h 1d; do
  curl -s -X POST "http://localhost/v1/files/upload" \
    -H "Authorization: Bearer app-xxxxxxxx" \
    -F "file=@./charts/xau_${tf}.png" \
    -F "user=gold-trader-001"
done
```

### 运行工作流

```bash
curl -X POST "http://localhost/v1/workflows/run" \
  -H "Authorization: Bearer app-xxxxxxxx" \
  -H "Content-Type: application/json" \
  -d @dify/api-examples/complete_workflow_input.json
```

注意：请求体需把 `body` 字段内容作为实际 POST body；或直接用脚本：

```bash
export DIFY_API_KEY=app-xxxxxxxx
python dify/api-examples/run_workflow.py \
  --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png
```

---

## 踩坑

| 问题 | 处理 |
|------|------|
| Vision 节点收不到图 | 确认视觉变量绑定的是 `chart_images` File List，不是单文件 |
| 周期分析错乱 | 检查上传顺序与 `chart_labels` 是否一致 |
| File List 类型报错 | 列表中只能有图片，不能混入 PDF |
| Vision 一次 4 图超限 | 换 GPT-4o；或降低图片分辨率 |
| `validation_ok=false` | 每周期 K 线不足 20 根，补全 `sample_kline.json` 级别数据 |

---

## 下一步

Dify 模块验证通过后，接入 TradingView Webhook + 截图服务，自动调用本 API。
