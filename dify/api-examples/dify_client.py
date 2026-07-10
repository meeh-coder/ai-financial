"""
Dify Workflow 后端客户端（方案 A：chart_images File List）

示例:
    from dify_client import DifyWorkflowClient

    client = DifyWorkflowClient("http://localhost", "app-xxx", "user-001")
    result = client.run_gold_analysis(kline, position, {
        "15m": Path("xau_15m.png"),
        "1h": Path("xau_1h.png"),
        "4h": Path("xau_4h.png"),
        "1d": Path("xau_1d.png"),
    })
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, BinaryIO, Union

import requests

ChartInput = Union[Path, bytes, BinaryIO, tuple[str, bytes]]
DEFAULT_LABELS = ["15m", "1h", "4h", "1d"]


class DifyWorkflowClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        user_id: str = "gold-trader-001",
        timeout_upload: int = 60,
        timeout_workflow: int = 300,
        include_files_array: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.user_id = user_id
        self.timeout_upload = timeout_upload
        self.timeout_workflow = timeout_workflow
        # 部分 Dify 版本要求顶层 files 数组与 inputs 同时存在
        self.include_files_array = include_files_array

    def _headers(self, json_body: bool = False) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if json_body:
            headers["Content-Type"] = "application/json"
        return headers

    def upload_image(
        self,
        file: ChartInput,
        filename: str | None = None,
    ) -> str:
        """
        上传单张图片，返回 upload_file_id。

        file 支持:
          - Path("xau_15m.png")
          - bytes
          - (filename, bytes) 元组
          - 已打开的 BinaryIO
        """
        if isinstance(file, tuple):
            filename, payload = file[0], file[1]
            mime = _guess_mime(filename)
            files = {"file": (filename, payload, mime)}
        elif isinstance(file, Path):
            filename = filename or file.name
            mime = _guess_mime(filename)
            files = {"file": (filename, file.open("rb"), mime)}
        elif isinstance(file, bytes):
            filename = filename or "chart.png"
            mime = _guess_mime(filename)
            files = {"file": (filename, file, mime)}
        else:
            filename = filename or "chart.png"
            mime = _guess_mime(filename)
            files = {"file": (filename, file, mime)}

        resp = requests.post(
            f"{self.base_url}/v1/files/upload",
            headers=self._headers(),
            files=files,
            data={"user": self.user_id},
            timeout=self.timeout_upload,
        )
        resp.raise_for_status()
        file_id = resp.json()["id"]
        return file_id

    def upload_images_ordered(
        self,
        images: dict[str, ChartInput],
        order: list[str] | None = None,
    ) -> list[str]:
        """按周期顺序上传，返回 upload_file_id 列表。"""
        order = order or DEFAULT_LABELS
        ids: list[str] = []
        for label in order:
            if label not in images:
                raise KeyError(f"缺少周期图片: {label}")
            file_id = self.upload_image(images[label], filename=f"xau_{label}.png")
            ids.append(file_id)
        return ids

    @staticmethod
    def file_ref_local(upload_file_id: str) -> dict[str, str]:
        return {
            "type": "image",
            "transfer_method": "local_file",
            "upload_file_id": upload_file_id,
        }

    @staticmethod
    def file_ref_remote(url: str) -> dict[str, str]:
        return {
            "type": "image",
            "transfer_method": "remote_url",
            "url": url,
        }

    def run_workflow(
        self,
        inputs: dict[str, Any],
        *,
        response_mode: str = "blocking",
        extra_files: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "inputs": inputs,
            "response_mode": response_mode,
            "user": self.user_id,
        }
        if extra_files is not None:
            body["files"] = extra_files
        elif self.include_files_array and "chart_images" in inputs:
            body["files"] = _build_files_array("chart_images", inputs["chart_images"])

        resp = requests.post(
            f"{self.base_url}/v1/workflows/run",
            headers=self._headers(json_body=True),
            json=body,
            timeout=self.timeout_workflow,
        )
        resp.raise_for_status()
        return resp.json()

    def run_gold_analysis(
        self,
        kline: dict[str, Any],
        position: dict[str, Any],
        chart_images: dict[str, ChartInput] | list[ChartInput],
        *,
        chart_labels: list[str] | None = None,
        risk_profile: str = "balanced",
        max_risk_pct: float = 2.0,
        use_remote_urls: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """
        一站式：上传图片 + 调用黄金交易工作流 + 解析 decision_json。

        chart_images: {"15m": bytes/Path, "1h": ..., "4h": ..., "1d": ...}
                      或按 15m/1h/4h/1d 顺序的 list
        use_remote_urls: 若提供 {"15m": "https://...", ...} 则跳过 upload
        """
        labels = chart_labels or DEFAULT_LABELS

        if use_remote_urls:
            refs = [self.file_ref_remote(use_remote_urls[lb]) for lb in labels]
        elif isinstance(chart_images, list):
            if len(chart_images) != 4:
                raise ValueError("chart_images 列表必须包含 4 张图")
            ids = [self.upload_image(img, filename=f"xau_{lb}.png") for lb, img in zip(labels, chart_images)]
            refs = [self.file_ref_local(fid) for fid in ids]
        else:
            ids = self.upload_images_ordered(chart_images, labels)
            refs = [self.file_ref_local(fid) for fid in ids]

        inputs = {
            "kline_json": json.dumps(kline, ensure_ascii=False, separators=(",", ":")),
            "position_json": json.dumps(position, ensure_ascii=False, separators=(",", ":")),
            "chart_images": refs,
            "chart_labels": json.dumps(labels, ensure_ascii=False),
            "risk_profile": risk_profile,
            "max_risk_pct": max_risk_pct,
        }

        raw = self.run_workflow(inputs)
        outputs = raw.get("data", {}).get("outputs", {})
        decision_str = outputs.get("decision_json", "{}")
        try:
            decision = json.loads(decision_str)
        except json.JSONDecodeError:
            decision = {"raw": decision_str}

        return {
            "workflow_run_id": raw.get("workflow_run_id"),
            "status": raw.get("data", {}).get("status"),
            "decision": decision,
            "raw": raw,
        }


def _guess_mime(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }.get(ext, "image/png")


def _build_files_array(variable: str, refs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    files = []
    for ref in refs:
        entry = {
            "variable": variable,
            "type": ref.get("type", "image"),
            "transfer_method": ref["transfer_method"],
        }
        if ref["transfer_method"] == "local_file":
            entry["upload_file_id"] = ref["upload_file_id"]
        else:
            entry["url"] = ref["url"]
        files.append(entry)
    return files
