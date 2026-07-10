#!/usr/bin/env python3
"""
本地端到端流水线演示（无需外部 Dify）

依次执行 dify/code-nodes 下的 4 个 Code 节点业务逻辑，串起完整分析链路：
  1. 01_validate_and_preprocess  -> 校验 K 线 + 计算指标
  2. 02_confluence_score         -> 多周期共振评分
  3. 03_risk_gate                -> 持仓风控闸门 + 建议手数
  4. 04_merge_output             -> 合并最终 decision_json

Vision / 数值 / 最终决策这几步在真实环境里由 Dify 内的 LLM 完成；
本脚本用内置的 mock LLM 输出替代，从而在没有 Dify / LLM 的情况下
把纯 Python 业务逻辑完整跑通并打印最终交易决策。

用法:
  cd dify/api-examples
  python3 run_pipeline_demo.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CODE_NODES = ROOT.parent / "code-nodes"


def run_code_node(filename: str, injected: dict) -> dict:
    """
    执行一个 Dify Code 节点文件。

    每个文件末尾都是 `result = main(<dify变量>)`，直接 import 会因缺少
    Dify 注入变量而 NameError。这里把输入变量预置进命名空间后 exec 源码，
    再取出 `result`（与 Dify 沙箱的执行方式一致）。
    """
    source = (CODE_NODES / filename).read_text(encoding="utf-8")
    namespace: dict = dict(injected)
    exec(compile(source, filename, "exec"), namespace)
    return namespace["result"]


# --- Mock LLM 输出（真实环境由 Dify 内的 Vision / 文本 LLM 生成）---

MOCK_NUMERIC_ANALYSIS = json.dumps(
    {
        "overall_direction": "LONG",
        "confidence": 0.72,
        "reasoning": "4h/1d 均线多头排列，价格站稳 EMA20 上方，动能偏多。",
    },
    ensure_ascii=False,
)

MOCK_VISION_ALL_CHARTS = json.dumps(
    {
        "charts": [
            {"timeframe": "15m", "direction": "LONG", "confidence": 0.6,
             "pattern": "higher-highs", "note": "短线回踩不破"},
            {"timeframe": "1h", "direction": "LONG", "confidence": 0.65,
             "pattern": "ascending-channel", "note": "上升通道内运行"},
            {"timeframe": "4h", "direction": "LONG", "confidence": 0.75,
             "pattern": "bull-flag", "note": "突破前高后回踩确认"},
            {"timeframe": "1d", "direction": "LONG", "confidence": 0.8,
             "pattern": "uptrend", "note": "创历史新高，趋势强劲"},
        ]
    },
    ensure_ascii=False,
)


def mock_final_decision(confluence: str, risk_context: str, suggested_lots: str) -> str:
    conf = json.loads(confluence)
    risk = json.loads(risk_context)
    return json.dumps(
        {
            "decision": {
                "direction": conf.get("direction", "NEUTRAL"),
                "confidence": conf.get("confidence", 0),
                "recommended_action": risk.get("recommended_action", "WAIT"),
                "order_type_suggestion": "MARKET",
            },
            "levels": {
                "entry_zone": [2355.0, 2358.0],
                "stop_loss": 2348.0,
                "take_profit": [2372.0, 2385.0],
                "invalidation_level": 2345.0,
            },
            "analysis": {
                "key_reasons": [
                    "多周期共振偏多，4h/1d 趋势一致向上",
                    "价格突破前高后回踩确认",
                ],
                "chart_patterns": ["bull-flag", "ascending-channel"],
            },
            "human_readable_summary": "多周期共振偏多，建议按计划顺势操作，严格止损。",
        },
        ensure_ascii=False,
    )


def main() -> None:
    kline_json = (ROOT / "sample_kline.json").read_text(encoding="utf-8")
    position_json = (ROOT / "sample_position.json").read_text(encoding="utf-8")
    risk_profile = "balanced"
    max_risk_pct = "2"

    print("=" * 70)
    print("步骤 1/4: 数据校验与技术指标预处理 (01_validate_and_preprocess.py)")
    step1 = run_code_node("01_validate_and_preprocess.py", {"kline_json": kline_json})
    print(f"  validation_ok = {step1['validation_ok']}")
    print(f"  validation_errors = {step1['validation_errors']}")
    if step1["validation_ok"] != "true":
        print("校验失败，终止。")
        return
    prep = json.loads(step1["preprocessed"])
    print(f"  major_bias = {prep['major_bias']}")
    for tf, a in prep["timeframe_analysis"].items():
        print(f"    [{tf}] trend={a['trend']} close={a['last_close']} "
              f"ema20={a['ema20']} rsi14={a['rsi14']} atr14={a['atr14']}")

    print("=" * 70)
    print("步骤 2/4: 多周期共振评分 (02_confluence_score.py)  [LLM 输出为 mock]")
    step2 = run_code_node(
        "02_confluence_score.py",
        {
            "preprocessed": step1["preprocessed"],
            "numeric_analysis": MOCK_NUMERIC_ANALYSIS,
            "vision_all_charts": MOCK_VISION_ALL_CHARTS,
        },
    )
    conf = json.loads(step2["confluence"])
    print(f"  direction={conf['direction']} confidence={conf['confidence']} "
          f"final_score={conf['final_score']}")
    print(f"  code_trend_score={conf['code_trend_score']} "
          f"vision_score={conf['vision_score']} numeric_llm_score={conf['numeric_llm_score']}")

    print("=" * 70)
    print("步骤 3/4: 持仓风控闸门 + 建议手数 (03_risk_gate.py)")
    step3 = run_code_node(
        "03_risk_gate.py",
        {
            "position_json": position_json,
            "confluence": step2["confluence"],
            "max_risk_pct": max_risk_pct,
            "risk_profile": risk_profile,
        },
    )
    risk = json.loads(step3["risk_context"])
    print(f"  risk_gate_passed = {step3['risk_gate_passed']}")
    print(f"  recommended_action = {risk['recommended_action']}")
    print(f"  suggested_lots = {step3['suggested_lots']}")
    print(f"  warnings = {risk['warnings']}")

    print("=" * 70)
    print("步骤 4/4: 合并最终决策 (04_merge_output.py)  [最终 LLM 输出为 mock]")
    final_llm_text = mock_final_decision(
        step2["confluence"], step3["risk_context"], step3["suggested_lots"]
    )
    step4 = run_code_node(
        "04_merge_output.py",
        {
            "final_llm_text": final_llm_text,
            "risk_context": step3["risk_context"],
            "confluence": step2["confluence"],
            "suggested_lots": step3["suggested_lots"],
            "preprocessed": step1["preprocessed"],
        },
    )

    print("=" * 70)
    print("最终交易决策 decision_json:")
    decision = json.loads(step4["decision_json"])
    print(json.dumps(decision, ensure_ascii=False, indent=2))
    print("=" * 70)
    print("流水线执行完成 ✅")


if __name__ == "__main__":
    main()
