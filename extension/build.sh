#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUT_ZIP="${SCRIPT_DIR}/donaraid-tiktok-live-connector.zip"

rm -f "${OUT_ZIP}"
(
  cd "${REPO_ROOT}"
  zip -qr "${OUT_ZIP}" extension \
    -x "extension/donaraid-tiktok-live-connector.zip" "extension/tests/*" \
       "extension/node_modules/*" "extension/package.json" "extension/package-lock.json"
)
echo "Built ${OUT_ZIP}"
echo "Install in Chrome via chrome://extensions -> Load unpacked -> extension/ or upload the zip to the Web Store."
