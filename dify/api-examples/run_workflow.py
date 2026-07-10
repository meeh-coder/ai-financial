#!/usr/bin/env python3
"""
命令行调用 Dify 黄金交易工作流（薄封装，基于 dify_client.py）

用法:
  pip install -r requirements.txt
  export DIFY_BASE_URL=http://localhost
  export DIFY_API_KEY=app-xxxxxxxx

  python run_workflow.py \\
    --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png

  python run_workflow.py --dry-run --charts ./charts/*.png
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dify_client import DifyWorkflowClient, _build_files_array

ROOT = Path(__file__).resolve().parent
CHART_ORDER = ["15m", "1h", "4h", "1d"]


def load_text_json(path: Path) -> str:
    obj = json.loads(path.read_text(encoding="utf-8"))
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def main() -> None:
    parser = argparse.ArgumentParser(description="调用 Dify 黄金交易工作流")
    parser.add_argument("--base-url", default=os.getenv("DIFY_BASE_URL", "http://localhost"))
    parser.add_argument("--api-key", default=os.getenv("DIFY_API_KEY", ""))
    parser.add_argument("--user-id", default=os.getenv("DIFY_USER_ID", "gold-trader-001"))
    parser.add_argument("--kline", type=Path, default=ROOT / "sample_kline.json")
    parser.add_argument("--position", type=Path, default=ROOT / "sample_position.json")
    parser.add_argument(
        "--charts",
        nargs=4,
        type=Path,
        metavar="PNG",
        help="按 15m 1h 4h 1d 顺序传 4 张截图",
    )
    parser.add_argument("--risk-profile", default="balanced")
    parser.add_argument("--max-risk-pct", type=float, default=2.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--no-files-array", action="store_true")
    args = parser.parse_args()

    if not args.charts:
        print("必须提供 4 张图: --charts 15m.png 1h.png 4h.png 1d.png", file=sys.stderr)
        sys.exit(1)

    kline_json = load_text_json(args.kline)
    position_json = load_text_json(args.position)

    if args.dry_run:
        chart_refs = [
            {"type": "image", "transfer_method": "local_file", "upload_file_id": f"<id-{lb}>"}
            for lb in CHART_ORDER
        ]
    else:
        if not args.api_key:
            print("请设置 DIFY_API_KEY", file=sys.stderr)
            sys.exit(1)
        client = DifyWorkflowClient(
            base_url=args.base_url,
            api_key=args.api_key,
            user_id=args.user_id,
        )
        chart_refs = []
        for lb, path in zip(CHART_ORDER, args.charts):
            fid = client.upload_image(path, filename=f"xau_{lb}.png")
            chart_refs.append(client.file_ref_local(fid))
            print(f"已上传 {lb}: {fid}")

    inputs = {
        "kline_json": kline_json,
        "position_json": position_json,
        "chart_images": chart_refs,
        "risk_profile": args.risk_profile,
        "max_risk_pct": args.max_risk_pct,
    }

    body = {
        "inputs": inputs,
        "response_mode": "blocking",
        "user": args.user_id,
    }
    if not args.no_files_array:
        body["files"] = _build_files_array("chart_images", chart_refs)

    print(json.dumps(body, ensure_ascii=False, indent=2))

    if args.dry_run:
        return

    result = client.run_workflow(inputs)
    print("\n=== Response ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    decision_str = result.get("data", {}).get("outputs", {}).get("decision_json")
    if decision_str:
        print("\n=== decision ===")
        print(json.dumps(json.loads(decision_str), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
