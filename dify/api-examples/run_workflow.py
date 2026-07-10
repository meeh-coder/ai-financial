#!/usr/bin/env python3
"""
本地 Dify 工作流调用示例（支持四图分开 / File List 合并）

用法:
  export DIFY_BASE_URL=http://localhost
  export DIFY_API_KEY=app-xxxxxxxx

  # 四图分开（chart_15m ~ chart_1d）
  python run_workflow.py --mode separate \\
    --chart-15m ./charts/xau_15m.png \\
    --chart-1h ./charts/xau_1h.png \\
    --chart-4h ./charts/xau_4h.png \\
    --chart-1d ./charts/xau_1d.png

  # 合并为 File List（chart_images + chart_labels）
  python run_workflow.py --mode merged \\
    --charts ./charts/xau_15m.png ./charts/xau_1h.png ./charts/xau_4h.png ./charts/xau_1d.png

  # 只打印请求体，不实际调用
  python run_workflow.py --mode merged --dry-run --charts ./charts/*.png
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = os.getenv("DIFY_BASE_URL", "http://localhost").rstrip("/")
API_KEY = os.getenv("DIFY_API_KEY", "")
USER_ID = os.getenv("DIFY_USER_ID", "gold-trader-001")

ROOT = Path(__file__).resolve().parent
DEFAULT_LABELS = ["15m", "1h", "4h", "1d"]


def upload_image(file_path: Path) -> str:
    url = f"{BASE_URL}/v1/files/upload"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    suffix = file_path.suffix.lower()
    mime = "image/png" if suffix == ".png" else "image/jpeg"
    with file_path.open("rb") as f:
        files = {"file": (file_path.name, f, mime)}
        data = {"user": USER_ID}
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=60)
    resp.raise_for_status()
    return resp.json()["id"]


def file_ref(upload_id: str) -> dict:
    return {
        "type": "image",
        "transfer_method": "local_file",
        "upload_file_id": upload_id,
    }


def load_text_json(path: Path) -> str:
    """读取 JSON 文件并压缩为 API 所需的字符串"""
    obj = json.loads(path.read_text(encoding="utf-8"))
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def build_inputs_separate(
    kline_json: str,
    position_json: str,
    chart_ids: dict[str, str],
    risk_profile: str,
    max_risk_pct: float,
) -> dict:
    return {
        "kline_json": kline_json,
        "position_json": position_json,
        "chart_15m": file_ref(chart_ids["15m"]),
        "chart_1h": file_ref(chart_ids["1h"]),
        "chart_4h": file_ref(chart_ids["4h"]),
        "chart_1d": file_ref(chart_ids["1d"]),
        "risk_profile": risk_profile,
        "max_risk_pct": max_risk_pct,
    }


def build_inputs_merged(
    kline_json: str,
    position_json: str,
    chart_ids: list[str],
    labels: list[str],
    risk_profile: str,
    max_risk_pct: float,
) -> dict:
    return {
        "kline_json": kline_json,
        "position_json": position_json,
        "chart_images": [file_ref(fid) for fid in chart_ids],
        "chart_labels": json.dumps(labels, ensure_ascii=False),
        "risk_profile": risk_profile,
        "max_risk_pct": max_risk_pct,
    }


def run_workflow(inputs: dict) -> dict:
    url = f"{BASE_URL}/v1/workflows/run"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "inputs": inputs,
        "response_mode": "blocking",
        "user": USER_ID,
    }
    resp = requests.post(url, headers=headers, json=body, timeout=300)
    resp.raise_for_status()
    return resp.json()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="调用 Dify 黄金交易工作流")
    parser.add_argument(
        "--mode",
        choices=["separate", "merged"],
        default="merged",
        help="separate=四个 chart_* 变量; merged=chart_images File List",
    )
    parser.add_argument("--kline", type=Path, default=ROOT / "sample_kline.json")
    parser.add_argument("--position", type=Path, default=ROOT / "sample_position.json")
    parser.add_argument("--chart-15m", type=Path, help="15m 截图（separate 模式）")
    parser.add_argument("--chart-1h", type=Path, help="1h 截图（separate 模式）")
    parser.add_argument("--chart-4h", type=Path, help="4h 截图（separate 模式）")
    parser.add_argument("--chart-1d", type=Path, help="1d 截图（separate 模式）")
    parser.add_argument(
        "--charts",
        nargs="+",
        type=Path,
        help="按 15m/1h/4h/1d 顺序传 4 张图（merged 模式）",
    )
    parser.add_argument(
        "--labels",
        nargs="+",
        default=DEFAULT_LABELS,
        help='周期标签，默认: 15m 1h 4h 1d',
    )
    parser.add_argument("--risk-profile", default="balanced")
    parser.add_argument("--max-risk-pct", type=float, default=2.0)
    parser.add_argument("--dry-run", action="store_true", help="只打印请求体")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    kline_json = load_text_json(args.kline)
    position_json = load_text_json(args.position)

    if args.mode == "separate":
        paths = {
            "15m": args.chart_15m,
            "1h": args.chart_1h,
            "4h": args.chart_4h,
            "1d": args.chart_1d,
        }
        if not all(paths.values()):
            print("separate 模式需要 --chart-15m --chart-1h --chart-4h --chart-1d", file=sys.stderr)
            sys.exit(1)
        if args.dry_run:
            chart_ids = {k: f"<upload-id-{k}>" for k in paths}
        else:
            if not API_KEY:
                print("请设置 DIFY_API_KEY", file=sys.stderr)
                sys.exit(1)
            chart_ids = {k: upload_image(p) for k, p in paths.items()}
        inputs = build_inputs_separate(
            kline_json, position_json, chart_ids, args.risk_profile, args.max_risk_pct
        )
    else:
        if not args.charts or len(args.charts) != 4:
            print("merged 模式需要 --charts 后跟 4 张图片路径", file=sys.stderr)
            sys.exit(1)
        if len(args.labels) != 4:
            print("--labels 必须 4 个，与 --charts 一一对应", file=sys.stderr)
            sys.exit(1)
        if args.dry_run:
            chart_ids = [f"<upload-id-{i}>" for i in range(4)]
        else:
            if not API_KEY:
                print("请设置 DIFY_API_KEY", file=sys.stderr)
                sys.exit(1)
            chart_ids = [upload_image(p) for p in args.charts]
        inputs = build_inputs_merged(
            kline_json, position_json, chart_ids, args.labels, args.risk_profile, args.max_risk_pct
        )

    payload = {
        "inputs": inputs,
        "response_mode": "blocking",
        "user": USER_ID,
    }

    print(json.dumps(payload, ensure_ascii=False, indent=2))

    if args.dry_run:
        return

    result = run_workflow(inputs)
    print("\n=== Response ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    outputs = result.get("data", {}).get("outputs", {})
    if "decision_json" in outputs:
        decision = json.loads(outputs["decision_json"])
        print("\n=== Parsed decision ===")
        print(json.dumps(decision, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
