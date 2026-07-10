"""
Dify Code 节点 2：多周期共振评分

Dify 配置：
- 语言：Python3
- 输入变量：
  - preprocessed (string)           # 来自节点 1
  - numeric_analysis (string)       # 来自 LLM 数值分析节点 text 输出
  - vision_15m (string)
  - vision_1h (string)
  - vision_4h (string)
  - vision_1d (string)
- 输出变量：
  - confluence (string)             # JSON 字符串
"""

import json
import re
from typing import Any


TF_WEIGHTS = {
    "1d": 0.25,
    "4h": 0.30,
    "1h": 0.25,
    "15m": 0.20,
}

TREND_SCORE = {
    "bullish": 1.0,
    "bearish": -1.0,
    "range": 0.0,
    "unknown": 0.0,
}


def extract_json_block(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None
    match = re.search(r"(\{.*\})", text, re.S)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            return None
    return None


def vision_bias(vision_text: str) -> float:
    data = extract_json_block(vision_text) or {}
    direction = str(data.get("direction", "NEUTRAL")).upper()
    confidence = float(data.get("confidence", 0.5) or 0.5)
    if direction == "LONG":
        return confidence
    if direction == "SHORT":
        return -confidence
    return 0.0


def main(
    preprocessed: str,
    numeric_analysis: str,
    vision_15m: str,
    vision_1h: str,
    vision_4h: str,
    vision_1d: str,
) -> dict[str, str]:
    prep = json.loads(preprocessed or "{}")
    tf_analysis = prep.get("timeframe_analysis", {})

    weighted_score = 0.0
    tf_directions: dict[str, str] = {}

    for tf, weight in TF_WEIGHTS.items():
        trend = tf_analysis.get(tf, {}).get("trend", "unknown")
        score = TREND_SCORE.get(trend, 0.0)
        weighted_score += score * weight
        tf_directions[tf] = trend

    vision_map = {
        "15m": vision_15m,
        "1h": vision_1h,
        "4h": vision_4h,
        "1d": vision_1d,
    }
    vision_score = 0.0
    vision_details: dict[str, Any] = {}
    for tf, weight in TF_WEIGHTS.items():
        vb = vision_bias(vision_map[tf])
        vision_score += vb * weight
        vision_details[tf] = extract_json_block(vision_map[tf]) or {"raw": vision_map[tf][:500]}

    # 数值面 LLM 结论（可选）
    numeric_data = extract_json_block(numeric_analysis) or {}
    llm_bias = 0.0
    llm_direction = str(numeric_data.get("overall_direction", "NEUTRAL")).upper()
    llm_conf = float(numeric_data.get("confidence", 0.5) or 0.5)
    if llm_direction == "LONG":
        llm_bias = llm_conf
    elif llm_direction == "SHORT":
        llm_bias = -llm_conf

    # 综合：代码趋势 40% + Vision 40% + LLM 数值 20%
    final_score = weighted_score * 0.4 + vision_score * 0.4 + llm_bias * 0.2
    final_score = max(-1.0, min(1.0, final_score))

    aligned = len({v for v in tf_directions.values() if v in ("bullish", "bearish")})
    same_dir = max(
        list(tf_directions.values()).count("bullish"),
        list(tf_directions.values()).count("bearish"),
    )
    alignment_ratio = same_dir / 4.0

    if final_score > 0.25:
        direction = "LONG"
    elif final_score < -0.25:
        direction = "SHORT"
    else:
        direction = "NEUTRAL"

    confidence = round(min(1.0, abs(final_score) + alignment_ratio * 0.15), 2)

    confluence = {
        "direction": direction,
        "confidence": confidence,
        "final_score": round(final_score, 4),
        "code_trend_score": round(weighted_score, 4),
        "vision_score": round(vision_score, 4),
        "numeric_llm_score": round(llm_bias, 4),
        "timeframe_directions": tf_directions,
        "alignment_ratio": round(alignment_ratio, 2),
        "vision_details": vision_details,
        "numeric_llm": numeric_data,
        "major_bias": prep.get("major_bias", "mixed"),
    }

    return {"confluence": json.dumps(confluence, ensure_ascii=False)}


result = main(
    preprocessed,
    numeric_analysis,
    vision_15m,
    vision_1h,
    vision_4h,
    vision_1d,
)
