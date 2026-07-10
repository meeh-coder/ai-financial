"""
Dify Code 节点 2（合并图表版）：多周期共振评分

适用于：
- 方案A：单个 Vision 节点输出 vision_all_charts（含 charts 数组）
- 方案B：单张拼图 Vision 输出

输入变量：
  - preprocessed (string)
  - numeric_analysis (string)
  - vision_all_charts (string)    # 合并 Vision 节点的 text 输出

输出变量：
  - confluence (string)
  - vision_15m (string)           # 兼容后续风控/决策节点，拆成四路字符串
  - vision_1h (string)
  - vision_4h (string)
  - vision_1d (string)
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
    for pattern in (r"```json\s*(\{.*?\})\s*```", r"(\{.*\})"):
        match = re.search(pattern, text, re.S)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                continue
    return None


def direction_to_score(direction: str, confidence: float) -> float:
    d = direction.upper()
    if d == "LONG":
        return confidence
    if d == "SHORT":
        return -confidence
    return 0.0


def split_vision_outputs(vision_all: dict[str, Any]) -> dict[str, str]:
    by_tf: dict[str, dict[str, Any]] = {}
    for item in vision_all.get("charts", []):
        tf = str(item.get("timeframe", "")).lower()
        if tf:
            by_tf[tf] = item

    return {
        "vision_15m": json.dumps(by_tf.get("15m", {}), ensure_ascii=False),
        "vision_1h": json.dumps(by_tf.get("1h", {}), ensure_ascii=False),
        "vision_4h": json.dumps(by_tf.get("4h", {}), ensure_ascii=False),
        "vision_1d": json.dumps(by_tf.get("1d", {}), ensure_ascii=False),
    }


def main(preprocessed: str, numeric_analysis: str, vision_all_charts: str) -> dict[str, str]:
    prep = json.loads(preprocessed or "{}")
    tf_analysis = prep.get("timeframe_analysis", {})

    weighted_score = 0.0
    tf_directions: dict[str, str] = {}
    for tf, weight in TF_WEIGHTS.items():
        trend = tf_analysis.get(tf, {}).get("trend", "unknown")
        weighted_score += TREND_SCORE.get(trend, 0.0) * weight
        tf_directions[tf] = trend

    vision_all = extract_json_block(vision_all_charts) or {}
    vision_score = 0.0
    vision_details: dict[str, Any] = {}

    for item in vision_all.get("charts", []):
        tf = str(item.get("timeframe", "")).lower()
        if tf not in TF_WEIGHTS:
            continue
        score = direction_to_score(
            str(item.get("direction", "NEUTRAL")),
            float(item.get("confidence", 0.5) or 0.5),
        )
        vision_score += score * TF_WEIGHTS[tf]
        vision_details[tf] = item

    numeric_data = extract_json_block(numeric_analysis) or {}
    llm_bias = 0.0
    llm_direction = str(numeric_data.get("overall_direction", "NEUTRAL")).upper()
    llm_conf = float(numeric_data.get("confidence", 0.5) or 0.5)
    if llm_direction == "LONG":
        llm_bias = llm_conf
    elif llm_direction == "SHORT":
        llm_bias = -llm_conf

    final_score = weighted_score * 0.4 + vision_score * 0.4 + llm_bias * 0.2
    final_score = max(-1.0, min(1.0, final_score))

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

    split = split_vision_outputs(vision_all)
    return {
        "confluence": json.dumps(confluence, ensure_ascii=False),
        **split,
    }


result = main(preprocessed, numeric_analysis, vision_all_charts)
