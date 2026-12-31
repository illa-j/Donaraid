#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
IMAGE_REPO="${IMAGE_REPO:?Set IMAGE_REPO, e.g. ghcr.io/<user>/donaraid-comfyui-worker}"
IMAGE_TAG="${IMAGE_TAG:-0.1.0}"

command -v docker >/dev/null 2>&1 || {
  echo "docker is required" >&2
  exit 1
}

cd "$ROOT"
docker buildx build \
  --platform linux/amd64 \
  -f infra/comfyui/worker/Dockerfile \
  -t "${IMAGE_REPO}:${IMAGE_TAG}" \
  --push \
  .
echo "Pushed ${IMAGE_REPO}:${IMAGE_TAG}"
