"""
Dify Code 节点 4：合并最终 JSON 输出（兜底结构化）

当最终 LLM 输出非标准 JSON 时，用此节点做兜底合并。
正常情况下也可让 LLM 直接输出，此节点作为保险。

输入：
  - final_llm_text (string)
  - risk_context (string)
  - confluence (string)
  - suggested_lots (string)
  - preprocessed (string)

输出：
  - decision_json (string)
"""

import json
import re
from typing import Any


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


def main(
    final_llm_text: str,
    risk_context: str,
    confluence: str,
    suggested_lots: str,
    preprocessed: str,
) -> dict[str, str]:
    llm_obj = extract_json_block(final_llm_text) or {}
    risk = json.loads(risk_context or "{}")
    conf = json.loads(confluence or "{}")
    prep = json.loads(preprocessed or "{}")

    direction = llm_obj.get("decision", {}).get("direction") or conf.get("direction", "NEUTRAL")
    confidence = llm_obj.get("decision", {}).get("confidence") or conf.get("confidence", 0)
    recommended_action = (
        llm_obj.get("decision", {}).get("recommended_action")
        or risk.get("recommended_action", "WAIT")
    )

    tf_summary = llm_obj.get("analysis", {}).get("timeframe_summary")
    if not tf_summary:
        tf_summary = {
            tf: prep.get("timeframe_analysis", {}).get(tf, {}).get("trend", "unknown")
            for tf in ("15m", "1h", "4h", "1d")
        }

    decision = {
        "decision": {
            "direction": direction,
            "confidence": confidence,
            "recommended_action": recommended_action,
            "order_type_suggestion": llm_obj.get("decision", {}).get("order_type_suggestion", "NONE"),
        },
        "levels": llm_obj.get("levels", {
            "entry_zone": [0, 0],
            "stop_loss": 0,
            "take_profit": [0],
            "invalidation_level": 0,
        }),
        "position_sizing": {
            "suggested_lots": float(suggested_lots or 0),
            "risk_amount": risk.get("risk_budget", {}).get("risk_amount", 0),
            "risk_percent": risk.get("risk_budget", {}).get("effective_risk_pct", 0),
        },
        "analysis": {
            "timeframe_summary": tf_summary,
            "confluence_score": conf.get("confidence", 0),
            "key_reasons": llm_obj.get("analysis", {}).get("key_reasons", []),
            "conflicts": llm_obj.get("analysis", {}).get("conflicts", risk.get("warnings", [])),
            "chart_patterns": llm_obj.get("analysis", {}).get("chart_patterns", []),
        },
        "risk_warnings": list({
            *(llm_obj.get("risk_warnings") or []),
            *(risk.get("warnings") or []),
        }),
        "human_readable_summary": llm_obj.get(
            "human_readable_summary",
            f"方向 {direction}，置信度 {confidence}，建议 {recommended_action}",
        ),
    }

    return {"decision_json": json.dumps(decision, ensure_ascii=False)}


result = main(final_llm_text, risk_context, confluence, suggested_lots, preprocessed)
