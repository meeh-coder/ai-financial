#!/usr/bin/env python3
"""
黄金交易分析 — 后端一站式入口脚本

用法:
  pip install -r requirements.txt
  export DIFY_BASE_URL=http://localhost
  export DIFY_API_KEY=app-xxxxxxxx

  python analyze_gold.py \\
    --chart-15m ./charts/xau_15m.png \\
    --chart-1h  ./charts/xau_1h.png \\
    --chart-4h  ./charts/xau_4h.png \\
    --chart-1d  ./charts/xau_1d.png

  # 自定义 K 线 / 持仓
  python analyze_gold.py --kline ./my_kline.json --position ./my_position.json --chart-15m ...
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# 同目录导入
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dify_client import DifyWorkflowClient

ROOT = Path(__file__).resolve().parent
CHART_ORDER = ["15m", "1h", "4h", "1d"]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="调用 Dify 黄金交易工作流")
    parser.add_argument("--base-url", default=os.getenv("DIFY_BASE_URL", "http://localhost"))
    parser.add_argument("--api-key", default=os.getenv("DIFY_API_KEY", ""))
    parser.add_argument("--user-id", default=os.getenv("DIFY_USER_ID", "gold-trader-001"))
    parser.add_argument("--kline", type=Path, default=ROOT / "sample_kline.json")
    parser.add_argument("--position", type=Path, default=ROOT / "sample_position.json")
    parser.add_argument("--chart-15m", type=Path, required=True)
    parser.add_argument("--chart-1h", type=Path, required=True)
    parser.add_argument("--chart-4h", type=Path, required=True)
    parser.add_argument("--chart-1d", type=Path, required=True)
    parser.add_argument("--risk-profile", default="balanced", choices=["conservative", "balanced", "aggressive"])
    parser.add_argument("--max-risk-pct", type=float, default=2.0)
    parser.add_argument("--no-files-array", action="store_true", help="不发送顶层 files 数组（旧版 Dify）")
    parser.add_argument("--output", type=Path, help="将 decision 写入 JSON 文件")
    args = parser.parse_args()

    if not args.api_key:
        print("错误: 请设置 DIFY_API_KEY 或 --api-key", file=sys.stderr)
        sys.exit(1)

    for p in (args.chart_15m, args.chart_1h, args.chart_4h, args.chart_1d):
        if not p.is_file():
            print(f"错误: 图片不存在 {p}", file=sys.stderr)
            sys.exit(1)

    client = DifyWorkflowClient(
        base_url=args.base_url,
        api_key=args.api_key,
        user_id=args.user_id,
        include_files_array=not args.no_files_array,
    )

    kline = load_json(args.kline)
    position = load_json(args.position)
    charts = {
        "15m": args.chart_15m,
        "1h": args.chart_1h,
        "4h": args.chart_4h,
        "1d": args.chart_1d,
    }

    print("上传图片并调用工作流...")
    result = client.run_gold_analysis(
        kline=kline,
        position=position,
        chart_images=charts,
        risk_profile=args.risk_profile,
        max_risk_pct=args.max_risk_pct,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if args.output:
        args.output.write_text(
            json.dumps(result["decision"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n决策已写入: {args.output}")


if __name__ == "__main__":
    main()
