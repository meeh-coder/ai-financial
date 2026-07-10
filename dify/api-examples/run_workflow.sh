#!/usr/bin/env bash
# 调用 Dify 黄金交易工作流（bash 版）
#
# 用法:
#   export DIFY_BASE_URL=http://localhost
#   export DIFY_API_KEY=app-xxxxxxxx
#   export DIFY_USER_ID=gold-trader-001
#
#   ./run_workflow.sh \
#     ./charts/xau_15m.png \
#     ./charts/xau_1h.png \
#     ./charts/xau_4h.png \
#     ./charts/xau_1d.png

set -euo pipefail

DIFY_BASE_URL="${DIFY_BASE_URL:-http://localhost}"
DIFY_API_KEY="${DIFY_API_KEY:?请设置 DIFY_API_KEY}"
DIFY_USER_ID="${DIFY_USER_ID:-gold-trader-001}"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
KLINE_FILE="${KLINE_FILE:-$SCRIPT_DIR/sample_kline.json}"
POSITION_FILE="${POSITION_FILE:-$SCRIPT_DIR/sample_position.json}"

if [[ $# -ne 4 ]]; then
  echo "用法: $0 <15m.png> <1h.png> <4h.png> <1d.png>" >&2
  exit 1
fi

upload_image() {
  local file_path="$1"
  local label="$2"
  curl -sS -X POST "${DIFY_BASE_URL%/}/v1/files/upload" \
    -H "Authorization: Bearer ${DIFY_API_KEY}" \
    -F "file=@${file_path};type=image/png" \
    -F "user=${DIFY_USER_ID}" \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])"
}

echo "上传 15m: $1"
ID_15M=$(upload_image "$1" "15m")
echo "上传 1h:  $2"
ID_1H=$(upload_image "$2" "1h")
echo "上传 4h:  $3"
ID_4H=$(upload_image "$3" "4h")
echo "上传 1d:  $4"
ID_1D=$(upload_image "$4" "1d")

KLINE_JSON=$(python3 -c "import json; print(json.dumps(json.load(open('$KLINE_FILE')), ensure_ascii=False, separators=(',', ':')))")
POSITION_JSON=$(python3 -c "import json; print(json.dumps(json.load(open('$POSITION_FILE')), ensure_ascii=False, separators=(',', ':')))")

REQUEST_BODY=$(python3 - <<PY
import json

kline = '''${KLINE_JSON}'''
position = '''${POSITION_JSON}'''

body = {
    "inputs": {
        "kline_json": kline,
        "position_json": position,
        "chart_images": [
            {"type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_15M}"},
            {"type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_1H}"},
            {"type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_4H}"},
            {"type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_1D}"},
        ],
        "risk_profile": "balanced",
        "max_risk_pct": 2,
    },
    "files": [
        {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_15M}"},
        {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_1H}"},
        {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_4H}"},
        {"variable": "chart_images", "type": "image", "transfer_method": "local_file", "upload_file_id": "${ID_1D}"},
    ],
    "response_mode": "blocking",
    "user": "${DIFY_USER_ID}",
}
print(json.dumps(body, ensure_ascii=False))
PY
)

echo "调用工作流..."
curl -sS -X POST "${DIFY_BASE_URL%/}/v1/workflows/run" \
  -H "Authorization: Bearer ${DIFY_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "${REQUEST_BODY}" \
  | python3 -m json.tool
