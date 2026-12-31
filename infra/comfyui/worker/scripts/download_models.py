#!/usr/bin/env python3
"""Download and verify baked ComfyUI models for the RunPod worker image.

No network volume is used: every weight lives under /opt/ComfyUI/models in the
docker image layer. Rebuilds reuse the cached model layer when manifest.json
does not change.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _request(url: str) -> Request:
    headers = {"User-Agent": "donaraid-worker-build/0.1"}
    token = os.environ.get("HF_TOKEN")
    if token and "huggingface.co" in url:
        headers["Authorization"] = f"Bearer {token}"
    return Request(url, headers=headers)


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_suffix(destination.suffix + ".part")
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with (
                urlopen(_request(url), timeout=120) as response,
                tmp.open("wb") as output,
            ):
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
            tmp.replace(destination)
            return
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            last_error = exc
            tmp.unlink(missing_ok=True)
            if attempt < 2:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"Failed to download {url}: {last_error}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).resolve().parents[2] / "models" / "manifest.json"),
    )
    parser.add_argument("--base-dir", default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    base_dir = Path(
        args.base_dir
        or os.environ.get("MODELS_DIR")
        or manifest.get("base_dir", "/opt/ComfyUI/models")
    )
    for entry in manifest["models"]:
        target = base_dir / entry["path"]
        expected_size = int(entry.get("size_bytes") or 0)
        expected_sha = str(entry.get("sha256") or "").lower()
        if target.is_file():
            if expected_size and target.stat().st_size != expected_size:
                target.unlink()
            elif expected_sha and sha256_file(target) != expected_sha:
                target.unlink()
            else:
                print(f"[ok] {entry['path']}")
                continue
        if args.dry_run:
            print(f"[dry-run] would download {entry['source']} -> {target}")
            continue
        print(f"[download] {entry['path']}")
        download(entry["source"], target)
        if expected_size and target.stat().st_size != expected_size:
            raise RuntimeError(
                f"{entry['path']}: size {target.stat().st_size} != {expected_size}"
            )
        if expected_sha and sha256_file(target) != expected_sha:
            raise RuntimeError(f"{entry['path']}: sha256 mismatch")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
