#!/usr/bin/env python3
"""
本地 Dify 工作流调用示例

用法:
  export DIFY_BASE_URL=http://localhost
  export DIFY_API_KEY=app-xxxxxxxx
  python run_workflow.py

注意:
- 图片需先通过 Dify 文件上传接口获取 upload_file_id
- 不同 Dify 版本 API 路径可能略有差异，以你本地 /docs 为准
"""

import json
import os
import sys
from pathlib import Path

import requests

BASE_URL = os.getenv("DIFY_BASE_URL", "http://localhost").rstrip("/")
API_KEY = os.getenv("DIFY_API_KEY", "")
USER_ID = os.getenv("DIFY_USER_ID", "gold-trader-001")

ROOT = Path(__file__).resolve().parent


def upload_image(file_path: Path) -> str:
    """上传图片，返回 upload_file_id"""
    url = f"{BASE_URL}/v1/files/upload"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    with file_path.open("rb") as f:
        files = {"file": (file_path.name, f, "image/png")}
        data = {"user": USER_ID}
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    return payload["id"]


def run_workflow(
    kline_json: str,
    position_json: str,
    chart_ids: dict[str, str],
    risk_profile: str = "balanced",
    max_risk_pct: float = 2.0,
) -> dict:
    url = f"{BASE_URL}/v1/workflows/run"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    def file_ref(upload_id: str):
        return {
            "type": "image",
            "transfer_method": "local_file",
            "upload_file_id": upload_id,
        }

    body = {
        "inputs": {
            "kline_json": kline_json,
            "position_json": position_json,
            "chart_15m": file_ref(chart_ids["15m"]),
            "chart_1h": file_ref(chart_ids["1h"]),
            "chart_4h": file_ref(chart_ids["4h"]),
            "chart_1d": file_ref(chart_ids["1d"]),
            "risk_profile": risk_profile,
            "max_risk_pct": max_risk_pct,
        },
        "response_mode": "blocking",
        "user": USER_ID,
    }

    resp = requests.post(url, headers=headers, json=body, timeout=300)
    resp.raise_for_status()
    return resp.json()


def main():
    if not API_KEY:
        print("请设置环境变量 DIFY_API_KEY", file=sys.stderr)
        sys.exit(1)

    kline = (ROOT / "sample_kline.json").read_text(encoding="utf-8")
    position = (ROOT / "sample_position.json").read_text(encoding="utf-8")

    # 若暂无截图，可先在 Dify 控制台手动测试；有图时取消注释：
    # chart_ids = {
    #     "15m": upload_image(Path("charts/xau_15m.png")),
    #     "1h": upload_image(Path("charts/xau_1h.png")),
    #     "4h": upload_image(Path("charts/xau_4h.png")),
    #     "1d": upload_image(Path("charts/xau_1d.png")),
    # }

    print("请先上传截图并填写 chart_ids，或在 Dify 控制台手动运行工作流")
    print("示例请求体 inputs 字段：")
    print(
        json.dumps(
            {
                "kline_json": "<JSON字符串>",
                "position_json": "<JSON字符串>",
                "chart_15m": {"type": "image", "transfer_method": "local_file", "upload_file_id": "<id>"},
                "risk_profile": "balanced",
                "max_risk_pct": 2,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
