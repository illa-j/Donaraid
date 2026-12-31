#!/usr/bin/env bash
set -euo pipefail

: "${RUNPOD_API_KEY:?Set RUNPOD_API_KEY}"
: "${IMAGE:?Set IMAGE=ghcr.io/<user>/donaraid-comfyui-worker:<tag>}"
: "${S3_PUBLIC_ENDPOINT_URL:?Set S3_PUBLIC_ENDPOINT_URL (reachable from RunPod)}"
: "${S3_BUCKET:?Set S3_BUCKET}"
: "${S3_ACCESS_KEY_ID:?Set S3_ACCESS_KEY_ID}"
: "${S3_SECRET_ACCESS_KEY:?Set S3_SECRET_ACCESS_KEY}"

GPU_ID="${GPU_ID:-NVIDIA RTX A6000}"
TEMPLATE_NAME="${TEMPLATE_NAME:-donaraid-comfyui-worker}"
ENDPOINT_NAME="${ENDPOINT_NAME:-donaraid-comfyui}"
CONTAINER_DISK_GB="${CONTAINER_DISK_GB:-80}"
WORKERS_MIN="${WORKERS_MIN:-0}"
WORKERS_MAX="${WORKERS_MAX:-2}"
IDLE_TIMEOUT="${IDLE_TIMEOUT:-30}"
EXECUTION_TIMEOUT="${EXECUTION_TIMEOUT:-3600}"
S3_REGION="${S3_REGION:-us-east-1}"
S3_PUBLIC_BASE_URL="${S3_PUBLIC_BASE_URL:-}"
ANIMATION_BRIDGE_BLENDER="${ANIMATION_BRIDGE_BLENDER:-/opt/blender/blender}"

command -v runpodctl >/dev/null 2>&1 || {
  echo "runpodctl is required: curl -sSL https://cli.runpod.net | bash" >&2
  exit 1
}
command -v python3 >/dev/null 2>&1 || {
  echo "python3 is required to parse runpodctl output" >&2
  exit 1
}

runpodctl user >/dev/null

export S3_PUBLIC_ENDPOINT_URL S3_BUCKET S3_ACCESS_KEY_ID S3_SECRET_ACCESS_KEY \
  S3_REGION S3_PUBLIC_BASE_URL ANIMATION_BRIDGE_BLENDER

ENV_JSON="$(python3 - <<'PY'
import json
import os
keys = [
    "S3_PUBLIC_ENDPOINT_URL",
    "S3_BUCKET",
    "S3_ACCESS_KEY_ID",
    "S3_SECRET_ACCESS_KEY",
    "S3_REGION",
    "S3_PUBLIC_BASE_URL",
    "ANIMATION_BRIDGE_BLENDER",
]
print(json.dumps({key: os.environ.get(key, "") for key in keys}))
PY
)"

echo "Creating serverless template ${TEMPLATE_NAME}..."
TEMPLATE_JSON="$(runpodctl template create \
  --name "${TEMPLATE_NAME}" \
  --serverless \
  --image "${IMAGE}" \
  --container-disk-in-gb "${CONTAINER_DISK_GB}" \
  --env "${ENV_JSON}")"
TEMPLATE_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<<"${TEMPLATE_JSON}")"

echo "Creating endpoint ${ENDPOINT_NAME} on ${GPU_ID} (template ${TEMPLATE_ID})..."
ENDPOINT_JSON="$(runpodctl serverless create \
  --name "${ENDPOINT_NAME}" \
  --template-id "${TEMPLATE_ID}" \
  --gpu-id "${GPU_ID}" \
  --min-cuda-version 12.8 \
  --workers-min "${WORKERS_MIN}" \
  --workers-max "${WORKERS_MAX}" \
  --idle-timeout "${IDLE_TIMEOUT}" \
  --execution-timeout "${EXECUTION_TIMEOUT}" \
  --flash-boot)"
ENDPOINT_ID="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<<"${ENDPOINT_JSON}")"

echo "Endpoint created: ${ENDPOINT_ID}"
echo "Set backend env: RUNPOD_ENDPOINT_ID=${ENDPOINT_ID}"
echo "Check health: runpodctl serverless health ${ENDPOINT_ID}"
echo "Stream logs:  runpodctl serverless logs ${ENDPOINT_ID} --follow"
