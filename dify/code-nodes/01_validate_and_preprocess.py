"""
Dify Code 节点 1：数据校验与技术指标预处理

Dify 配置：
- 语言：Python3
- 输入变量：
  - kline_json (string)
- 输出变量：
  - validation_ok (string)  "true" | "false"
  - validation_errors (string)  JSON 数组字符串
  - preprocessed (string)  JSON 字符串
"""

import json
import math
from typing import Any


REQUIRED_TFS = ("15m", "1h", "4h", "1d")
MIN_BARS = 20


def ema(values: list[float], period: int) -> list[float | None]:
    if len(values) < period:
        return [None] * len(values)
    k = 2 / (period + 1)
    out: list[float | None] = [None] * (period - 1)
    seed = sum(values[:period]) / period
    out.append(seed)
    prev = seed
    for v in values[period:]:
        prev = v * k + prev * (1 - k)
        out.append(prev)
    return out


def rsi(values: list[float], period: int = 14) -> float | None:
    if len(values) <= period:
        return None
    gains, losses = [], []
    for i in range(1, len(values)):
        delta = values[i] - values[i - 1]
        gains.append(max(delta, 0))
        losses.append(max(-delta, 0))
    if len(gains) < period:
        return None
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return round(100 - (100 / (1 + rs)), 2)


def atr(bars: list[dict[str, Any]], period: int = 14) -> float | None:
    if len(bars) <= period:
        return None
    trs = []
    for i in range(1, len(bars)):
        h, l, pc = bars[i]["h"], bars[i]["l"], bars[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(trs) < period:
        return None
    return round(sum(trs[-period:]) / period, 4)


def trend_label(close: float, ema20: float | None, ema50: float | None) -> str:
    if ema20 is None or ema50 is None:
        return "unknown"
    if close > ema20 > ema50:
        return "bullish"
    if close < ema20 < ema50:
        return "bearish"
    return "range"


def support_resistance(bars: list[dict[str, Any]], lookback: int = 20) -> dict[str, float]:
    window = bars[-lookback:]
    return {
        "recent_high": max(b["h"] for b in window),
        "recent_low": min(b["l"] for b in window),
        "last_close": bars[-1]["c"],
    }


def volume_signal(bars: list[dict[str, Any]], lookback: int = 20) -> str:
    vols = [b["v"] for b in bars[-lookback:]]
    if not vols:
        return "unknown"
    avg = sum(vols[:-1]) / max(len(vols) - 1, 1)
    last = vols[-1]
    if last > avg * 1.5:
        return "volume_spike"
    if last < avg * 0.6:
        return "volume_dry"
    return "normal"


def analyze_timeframe(tf: str, bars: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [b["c"] for b in bars]
    ema20 = ema(closes, 20)
    ema50 = ema(closes, 50)
    last_close = closes[-1]
    e20, e50 = ema20[-1], ema50[-1]
    sr = support_resistance(bars)
    return {
        "timeframe": tf,
        "last_close": last_close,
        "ema20": round(e20, 4) if e20 is not None else None,
        "ema50": round(e50, 4) if e50 is not None else None,
        "rsi14": rsi(closes, 14),
        "atr14": atr(bars, 14),
        "trend": trend_label(last_close, e20, e50),
        "support_resistance": sr,
        "volume_signal": volume_signal(bars),
        "bar_count": len(bars),
    }


def main(kline_json: str) -> dict[str, str]:
    errors: list[str] = []

    try:
        payload = json.loads(kline_json)
    except json.JSONDecodeError as e:
        return {
            "validation_ok": "false",
            "validation_errors": json.dumps([f"JSON 解析失败: {e}"], ensure_ascii=False),
            "preprocessed": "{}",
        }

    for key in ("symbol", "source", "timestamp", "timeframes"):
        if key not in payload:
            errors.append(f"缺少字段: {key}")

    if payload.get("source") != "tradingview":
        errors.append("source 必须为 tradingview")

    timeframes = payload.get("timeframes", {})
    for tf in REQUIRED_TFS:
        tf_data = timeframes.get(tf)
        if not tf_data:
            errors.append(f"缺少周期: {tf}")
            continue
        bars = tf_data.get("bars", [])
        if len(bars) < MIN_BARS:
            errors.append(f"{tf} K线不足 {MIN_BARS} 根，当前 {len(bars)}")
        if tf_data.get("count") != len(bars):
            errors.append(f"{tf} count 与 bars.length 不一致")

    if errors:
        return {
            "validation_ok": "false",
            "validation_errors": json.dumps(errors, ensure_ascii=False),
            "preprocessed": "{}",
        }

    tf_analysis = {}
    for tf in REQUIRED_TFS:
        tf_analysis[tf] = analyze_timeframe(tf, timeframes[tf]["bars"])

    # 大周期定方向，小周期找入场
    major = [tf_analysis["4h"]["trend"], tf_analysis["1d"]["trend"]]
    major_bull = major.count("bullish")
    major_bear = major.count("bearish")

    if major_bull >= 2:
        bias = "bullish"
    elif major_bear >= 2:
        bias = "bearish"
    else:
        bias = "mixed"

    preprocessed = {
        "symbol": payload["symbol"],
        "timestamp": payload["timestamp"],
        "major_bias": bias,
        "timeframe_analysis": tf_analysis,
    }

    return {
        "validation_ok": "true",
        "validation_errors": "[]",
        "preprocessed": json.dumps(preprocessed, ensure_ascii=False),
    }


# Dify 入口：函数名必须是 main，参数名与输入变量一致
result = main(kline_json)
