#!/usr/bin/env python3
"""Reproducible MIT client to evaluate MangaTranslate Production API v3 on Manga-OCR-Bench.

Reads a personal API key from the ``MANGA_API_KEY`` environment variable and invokes
the public REST API v3 workflow (``translate/uploads`` -> presigned S3 PUT ->
``translate`` -> poll ``tasks/{id}`` -> fetch Document v5 ``blocks[i].text.source``)
against ``https://www.mangatranslate.com/api/v3/`` to produce
``benchmarks/predictions/mangatranslate_api_v3.jsonl``.

Zero third-party runtime dependencies (Python >= 3.10 standard library only).

Example:
    MANGA_API_KEY=<your-personal-key> python3 benchmarks/run_mangatranslate_api.py
    manga-ocr-bench --ground-truth dataset/ground_truth.jsonl \
        --predictions benchmarks/predictions/mangatranslate_api_v3.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GROUND_TRUTH = REPO_ROOT / "dataset" / "ground_truth.jsonl"
DEFAULT_OUTPUT = REPO_ROOT / "benchmarks" / "predictions" / "mangatranslate_api_v3.jsonl"
# Public REST API v3 route mount on www.mangatranslate.com is `/api/v3/api/...`
# (see https://www.mangatranslate.com/developers/api-examples/).
DEFAULT_API_BASE = "https://www.mangatranslate.com/api/v3/api"
TERMINAL_STATUSES = frozenset(
    {"completed", "succeeded", "partial", "partially_completed", "failed", "error"}
)


def _redact_secrets(text: str, token: str = "") -> str:
    if token:
        text = text.replace(token, "[REDACTED]")
    text = re.sub(r"(?i)bearer\s+\S+", "Bearer [REDACTED]", text)
    return text[:500]


def _resolve_url(api_base: str, path_or_url: str) -> str:
    if path_or_url.startswith(("http://", "https://")):
        return path_or_url
    parsed = urllib.parse.urlsplit(api_base)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if path_or_url.startswith("/"):
        return f"{origin}{path_or_url}"
    return f"{api_base.rstrip('/')}/{path_or_url.lstrip('/')}"


def http_json(
    url: str,
    *,
    method: str = "GET",
    token: str,
    body: dict[str, Any] | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: float = 120.0,
) -> dict[str, Any]:
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
        "User-Agent": "Manga-OCR-Bench/3.2.1",
    }
    data: bytes | None = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    safe_url = urllib.parse.urlsplit(url)._replace(query="", fragment="").geturl()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read().decode("utf-8")
            return json.loads(payload)
    except urllib.error.HTTPError as exc:
        err_body = _redact_secrets(exc.read().decode("utf-8", errors="replace"), token=token)
        raise RuntimeError(f"HTTP {exc.code} on {method} {safe_url}: {err_body}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error on {method} {safe_url}: {_redact_secrets(str(exc.reason), token=token)}") from None


def upload_bytes(url: str, headers: dict[str, str], raw: bytes, timeout: float = 180.0) -> None:
    req = urllib.request.Request(url, data=raw, headers=headers, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if not (200 <= resp.status < 300):
                raise RuntimeError(f"Presigned S3 PUT failed with HTTP {resp.status}")
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Presigned S3 PUT failed with HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Presigned S3 PUT network error: {type(exc.reason).__name__}") from None


def extract_regions_from_document(doc_payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract ordered OCR source regions from a MangaTranslate Document v5 payload."""
    doc = doc_payload.get("document") if isinstance(doc_payload.get("document"), dict) else doc_payload
    blocks = doc.get("blocks") or doc.get("regions") or []
    regions: list[dict[str, Any]] = []
    order = 0
    for block in blocks:
        if not isinstance(block, dict):
            continue
        if block.get("visible") is False:
            continue
        text_field = block.get("text")
        if isinstance(text_field, dict):
            raw_text = text_field.get("source") or text_field.get("original") or ""
        elif isinstance(text_field, str):
            raw_text = text_field
        else:
            raw_text = block.get("source_text") or block.get("ocr_text") or ""
        if isinstance(raw_text, list):
            raw_text = "\n".join(str(part) for part in raw_text)
        source_text = str(raw_text).strip()
        if not source_text:
            continue

        raw_type = str(block.get("block_type") or block.get("kind") or block.get("role") or "").lower()
        is_sfx = bool(block.get("is_sfx")) or raw_type == "sfx"
        order += 1
        regions.append(
            {
                "order": order,
                "kind": "sfx" if is_sfx else "ocr_box",
                "is_sfx": is_sfx,
                "text": source_text,
            }
        )
    return regions


def run_batch(
    *,
    api_base: str,
    token: str,
    dataset_dir: Path,
    samples: list[dict[str, Any]],
    target_language: str,
    translator: str,
    poll_interval: float,
    poll_timeout: float,
) -> dict[str, list[dict[str, Any]]]:
    manifest: list[dict[str, Any]] = []
    raw_images: list[bytes] = []
    for sample in samples:
        img_path = dataset_dir / sample["image_path"]
        raw = img_path.read_bytes()
        raw_images.append(raw)
        content_type = mimetypes.guess_type(str(img_path))[0] or "image/png"
        manifest.append(
            {
                "filename": img_path.name,
                "size": len(raw),
                "content_type": content_type,
                "content_sha256": hashlib.sha256(raw).hexdigest(),
            }
        )

    print(
        f"[target={target_language}] Requesting upload intents for {len(samples)} plate(s)...",
        flush=True,
    )
    prep = http_json(
        _resolve_url(api_base, "translate/uploads"),
        method="POST",
        token=token,
        body={"files": manifest},
        extra_headers={"Idempotency-Key": str(uuid.uuid4())},
    )["data"]

    refs: list[dict[str, Any]] = []
    for item in prep["files"]:
        idx = int(item["index"])
        upload_bytes(item["upload"]["url"], item["upload"]["headers"], raw_images[idx])
        refs.append({"index": idx, "upload_intent": item["upload_intent"]})

    trans = http_json(
        _resolve_url(api_base, "translate"),
        method="POST",
        token=token,
        body={
            "upload_id": prep["upload_id"],
            "files": refs,
            "target_language": target_language,
            "translator": translator,
            "font": "auto",
        },
        timeout=300.0,
    )["data"]
    task_id = trans["task_id"]
    print(f"[target={target_language}] Submitted task_id={task_id}", flush=True)

    deadline = time.monotonic() + poll_timeout
    task_data: dict[str, Any] = {}
    while time.monotonic() < deadline:
        task_data = http_json(
            _resolve_url(api_base, f"tasks/{task_id}"),
            method="GET",
            token=token,
        )["data"]
        status = str(task_data.get("status") or "").lower()
        terminal = bool(task_data.get("terminal"))
        completed = task_data.get("completed", 0)
        failed = task_data.get("failed", 0)
        total = task_data.get("total", len(samples))
        print(
            f"  task={task_id} status={status} completed={completed} failed={failed}/{total}",
            flush=True,
        )
        if terminal or status in TERMINAL_STATUSES:
            break
        time.sleep(poll_interval)
    else:
        raise TimeoutError(f"Task {task_id} did not reach a terminal state within {poll_timeout:.0f}s")

    final_status = str(task_data.get("status") or "").lower()
    if final_status in {"failed", "error"}:
        err_msg = _redact_secrets(str(task_data.get("error") or task_data.get("message") or "task failed"), token=token)
        raise RuntimeError(f"Task {task_id} failed with status={final_status}: {err_msg}")

    items = task_data.get("items") or task_data.get("images") or []
    regions_by_sample: dict[str, list[dict[str, Any]]] = {}
    for idx, sample in enumerate(samples):
        filename = Path(sample["image_path"]).name
        rec = next(
            (it for it in items if it.get("index") == idx or it.get("filename") == filename),
            items[idx] if idx < len(items) else None,
        )
        if not rec:
            raise RuntimeError(f"Missing result item for sample_id={sample['sample_id']}")
        item_status = str(rec.get("status") or "").lower()
        if item_status in {"failed", "error"} or rec.get("error"):
            err_msg = _redact_secrets(str(rec.get("error") or rec.get("message") or item_status), token=token)
            raise RuntimeError(f"Plate {sample['sample_id']} failed (status={item_status}): {err_msg}")
        doc_url = rec.get("document_url")
        if not doc_url:
            batch_id = rec.get("batch_id") or task_id
            image_id = rec.get("image_id") or rec.get("id")
            if not image_id:
                raise RuntimeError(f"Missing image_id/document_url for sample_id={sample['sample_id']}")
            doc_url = f"tasks/{batch_id}/images/{image_id}/document"
        doc_payload = http_json(_resolve_url(api_base, doc_url), method="GET", token=token)["data"]
        regions_by_sample[sample["sample_id"]] = extract_regions_from_document(doc_payload)
    return regions_by_sample


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run Manga-OCR-Bench plates against the public MangaTranslate Production API v3 "
            "and write predictions JSONL (reads personal API key from MANGA_API_KEY)."
        )
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=DEFAULT_GROUND_TRUTH,
        help="Path to dataset/ground_truth.jsonl.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Destination predictions JSONL file.",
    )
    parser.add_argument(
        "--api-base",
        default=DEFAULT_API_BASE,
        help="Base URL for MangaTranslate REST API v3 (default: https://www.mangatranslate.com/api/v3/api).",
    )
    parser.add_argument(
        "--translator",
        default="auto",
        help="Translator parameter passed to POST /translate (default: auto).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=20,
        help="Maximum plates per upload/translate batch (default: 20).",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=4.0,
        help="Seconds between task status polls (default: 4.0).",
    )
    parser.add_argument(
        "--poll-timeout",
        type=float,
        default=480.0,
        help="Maximum seconds to wait for a batch task to finish (default: 480.0).",
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Immediately score the generated predictions with manga-ocr-bench.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    token = os.environ.get("MANGA_API_KEY", "").strip()
    if not token:
        print(
            "Error: MANGA_API_KEY environment variable is required.\n"
            "Create a personal API key at https://www.mangatranslate.com/ and run:\n"
            "  MANGA_API_KEY=<your-key> python3 benchmarks/run_mangatranslate_api.py",
            file=sys.stderr,
        )
        return 2

    if args.batch_size < 1:
        print("Error: --batch-size must be >= 1.", file=sys.stderr)
        return 2
    if args.poll_interval <= 0:
        print("Error: --poll-interval must be > 0.", file=sys.stderr)
        return 2
    if args.poll_timeout <= 0:
        print("Error: --poll-timeout must be > 0.", file=sys.stderr)
        return 2

    gt_path: Path = args.ground_truth.resolve()
    dataset_dir = gt_path.parent
    samples = [
        json.loads(line)
        for line in gt_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    # Group by target_language != source_language so every plate runs full OCR + Document v5.
    groups = [
        ("en", [s for s in samples if str(s.get("language", "")).lower() != "en"]),
        ("zh-CN", [s for s in samples if str(s.get("language", "")).lower() == "en"]),
    ]

    regions_by_sample: dict[str, list[dict[str, Any]]] = {}
    for target_lang, group in groups:
        for start in range(0, len(group), args.batch_size):
            chunk = group[start : start + args.batch_size]
            if not chunk:
                continue
            regions_by_sample.update(
                run_batch(
                    api_base=args.api_base,
                    token=token,
                    dataset_dir=dataset_dir,
                    samples=chunk,
                    target_language=target_lang,
                    translator=args.translator,
                    poll_interval=args.poll_interval,
                    poll_timeout=args.poll_timeout,
                )
            )

    rows = [
        {
            "sample_id": s["sample_id"],
            "regions": regions_by_sample.get(s["sample_id"], []),
        }
        for s in samples
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(rows)} predictions to {args.output}")

    if args.evaluate:
        sys.path.insert(0, str(REPO_ROOT / "src"))
        import manga_ocr_bench as mob  # noqa: E402

        return mob.main(["--ground-truth", str(gt_path), "--predictions", str(args.output)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
