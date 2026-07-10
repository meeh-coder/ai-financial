"""
Dify Code 节点 3：持仓风控闸门 + 建议手数

Dify 配置：
- 语言：Python3
- 输入变量：
  - position_json (string)
  - confluence (string)              # 来自节点 2
  - max_risk_pct (string)            # 来自 Start，如 "2"
  - risk_profile (string)            # conservative | balanced | aggressive
- 输出变量：
  - risk_gate_passed (string)        # "true" | "false"
  - risk_context (string)            # JSON
  - suggested_lots (string)
"""

import json
from typing import Any


PROFILE_MULTIPLIER = {
    "conservative": 0.5,
    "balanced": 1.0,
    "aggressive": 1.5,
}

MIN_CONFIDENCE = 0.60
MAX_TOTAL_EXPOSURE_LOTS = 2.0


def pip_value_per_lot(symbol: str) -> float:
    # 黄金 XAUUSD：1 标准手，价格变动 1 USD 约等于 100 USD 盈亏（简化）
    sym = symbol.upper()
    if "XAU" in sym or "GOLD" in sym:
        return 100.0
    return 10.0


def main(
    position_json: str,
    confluence: str,
    max_risk_pct: str,
    risk_profile: str,
) -> dict[str, str]:
    warnings: list[str] = []
    gate_passed = True

    try:
        positions = json.loads(position_json or "{}")
    except json.JSONDecodeError:
        return {
            "risk_gate_passed": "false",
            "risk_context": json.dumps({"errors": ["position_json 无法解析"]}, ensure_ascii=False),
            "suggested_lots": "0",
        }

    try:
        conf = json.loads(confluence or "{}")
    except json.JSONDecodeError:
        conf = {"direction": "NEUTRAL", "confidence": 0}

    account = positions.get("account", {})
    open_positions = positions.get("positions", [])
    pending = positions.get("pending_orders", [])

    balance = float(account.get("balance", 0) or 0)
    equity = float(account.get("equity", balance) or balance)
    free_margin = float(account.get("free_margin", 0) or 0)

    max_risk = float(max_risk_pct or "2")
    profile_mult = PROFILE_MULTIPLIER.get((risk_profile or "balanced").lower(), 1.0)
    effective_risk_pct = max_risk * profile_mult

    confidence = float(conf.get("confidence", 0) or 0)
    direction = conf.get("direction", "NEUTRAL")

    if confidence < MIN_CONFIDENCE:
        gate_passed = False
        warnings.append(f"置信度 {confidence} 低于阈值 {MIN_CONFIDENCE}，建议观望")

    if direction == "NEUTRAL":
        gate_passed = False
        warnings.append("多周期共振为中性，不建议新开仓")

    total_lots = sum(float(p.get("lots", 0) or 0) for p in open_positions)
    if total_lots >= MAX_TOTAL_EXPOSURE_LOTS:
        gate_passed = False
        warnings.append(f"总持仓 {total_lots} 手已达上限 {MAX_TOTAL_EXPOSURE_LOTS}")

    no_sl_positions = [p for p in open_positions if p.get("sl") in (None, 0, "")]
    if no_sl_positions:
        warnings.append(f"存在 {len(no_sl_positions)} 笔持仓未设置止损")

    # 同向/反向持仓检查
    xau_positions = [
        p for p in open_positions
        if "XAU" in str(p.get("symbol", "")).upper() or "GOLD" in str(p.get("symbol", "")).upper()
    ]
    net_side = None
    for p in xau_positions:
        side = p.get("side", "").upper()
        lots = float(p.get("lots", 0) or 0)
        if side == "BUY":
            net_side = "LONG" if net_side is None else net_side
        elif side == "SELL":
            net_side = "SHORT" if net_side is None else net_side

    recommended_action = "WAIT"
    if direction in ("LONG", "SHORT"):
        if not xau_positions:
            recommended_action = "OPEN" if gate_passed else "WAIT"
        elif net_side == direction:
            recommended_action = "ADD" if gate_passed else "HOLD"
        else:
            recommended_action = "REDUCE"
            warnings.append("当前持仓方向与新信号相反，优先考虑减仓或平仓")

    # 手数估算：风险金额 / (止损距离 * 每手点值)
    preprocessed_atr = None
    tf_data = conf.get("numeric_llm", {})
    # 尝试从 confluence 里拿 1h ATR，若没有则默认 8 美元
    stop_distance = 8.0
    risk_amount = equity * (effective_risk_pct / 100.0)
    symbol = "XAUUSD"
    if xau_positions:
        symbol = xau_positions[0].get("symbol", symbol)

    pip_val = pip_value_per_lot(symbol)
    raw_lots = risk_amount / max(stop_distance * pip_val, 1e-6)
    suggested_lots = round(max(0.01, min(raw_lots, 1.0)), 2)

    if free_margin < risk_amount:
        gate_passed = False
        warnings.append("可用保证金不足，无法按目标风险开仓")
        suggested_lots = 0.0

    risk_context = {
        "gate_passed": gate_passed,
        "warnings": warnings,
        "recommended_action": recommended_action,
        "account": {
            "balance": balance,
            "equity": equity,
            "free_margin": free_margin,
        },
        "exposure": {
            "total_lots": total_lots,
            "xau_positions_count": len(xau_positions),
            "pending_orders_count": len(pending),
        },
        "risk_budget": {
            "max_risk_pct": max_risk,
            "effective_risk_pct": effective_risk_pct,
            "risk_amount": round(risk_amount, 2),
            "assumed_stop_distance": stop_distance,
        },
        "signal": {
            "direction": direction,
            "confidence": confidence,
        },
    }

    return {
        "risk_gate_passed": "true" if gate_passed else "false",
        "risk_context": json.dumps(risk_context, ensure_ascii=False),
        "suggested_lots": str(suggested_lots),
    }


result = main(position_json, confluence, max_risk_pct, risk_profile)
