#!/usr/bin/env python3
"""Upload truncated silent-verify failure logs to a private repo branch.

Never prints log contents, API response bodies, or tokens to stdout/stderr.
Uses an orphan ``ci-logs`` branch so private source history is untouched.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 200_000
BRANCH = os.environ.get("PRIVATE_LOG_UPLOAD_BRANCH", "ci-logs")


def api_request(method: str, url: str, token: str, payload: dict | None = None) -> tuple[int, dict]:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "fanqie-silent-verify",
    }
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        return exc.code, {}
    except Exception:
        return 0, {}


def ensure_branch(repo: str, token: str, branch: str) -> tuple[int, bool]:
    """Return (http_status, exists_or_created)."""
    base = f"https://api.github.com/repos/{repo}"
    code, _ = api_request("GET", f"{base}/git/ref/heads/{branch}", token)
    if code == 200:
        return 200, True
    if code != 404:
        return code, False

    readme = b"# CI verify failure logs\n"
    code, blob = api_request(
        "POST",
        f"{base}/git/blobs",
        token,
        {"content": base64.b64encode(readme).decode("ascii"), "encoding": "base64"},
    )
    if code not in (200, 201) or "sha" not in blob:
        return code, False

    code, tree = api_request(
        "POST",
        f"{base}/git/trees",
        token,
        {"tree": [{"path": "README.md", "mode": "100644", "type": "blob", "sha": blob["sha"]}]},
    )
    if code not in (200, 201) or "sha" not in tree:
        return code, False

    code, commit = api_request(
        "POST",
        f"{base}/git/commits",
        token,
        {"message": "chore: initialize ci-logs orphan branch", "tree": tree["sha"], "parents": []},
    )
    if code not in (200, 201) or "sha" not in commit:
        return code, False

    code, _ = api_request(
        "POST",
        f"{base}/git/refs",
        token,
        {"ref": f"refs/heads/{branch}", "sha": commit["sha"]},
    )
    return code, code in (200, 201, 422)


def build_payload_text(log_dir: Path, failed_names: list[str], run_id: str, commit_sha: str) -> bytes:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    chunks: list[bytes] = [
        f"# silent-verify failure log\n# run_id: {run_id}\n# commit: {commit_sha}\n# time: {ts}\n# failed: {', '.join(failed_names)}\n\n".encode("utf-8")
    ]
    budget = max(16_000, MAX_BYTES // max(1, len(failed_names)))
    for name in failed_names:
        chunks.append(f"=== {name} ===\n".encode("utf-8"))
        log_path = log_dir / f"{name}.log"
        if not log_path.is_file():
            chunks.append(b"(no log file captured)\n\n")
            continue
        raw = log_path.read_bytes()
        if len(raw) > budget:
            chunks.append(f"(truncated to last {budget} of {len(raw)} bytes)\n".encode("utf-8"))
            raw = raw[-budget:]
        chunks.append(raw)
        if not raw.endswith(b"\n"):
            chunks.append(b"\n")
        chunks.append(b"\n")
    return b"".join(chunks)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        return 0
    repo = os.environ.get("PRIVATE_LOG_UPLOAD_REPO", "").strip()
    token = os.environ.get("PRIVATE_SOURCE_TOKEN", "").strip()
    if not repo or not token:
        return 0

    log_dir = Path(argv[1])
    failed_names = [name for name in argv[2:] if name and name != "checklist-sync"]
    if not failed_names:
        return 0

    run_id = os.environ.get("VERIFY_RUN_ID", os.environ.get("GITHUB_RUN_ID", "local")).strip() or "local"
    commit_sha = os.environ.get("VERIFY_SOURCE_SHA", "unknown").strip() or "unknown"
    short_sha = commit_sha[:7]

    code, ok = ensure_branch(repo, token, BRANCH)
    if not ok:
        print(f"警告  未能准备私有日志分支 {BRANCH}（HTTP {code}），请确认 PRIVATE_SOURCE_TOKEN 具有 Contents: write 权限。")
        return 0

    content_bytes = build_payload_text(log_dir, failed_names, run_id, commit_sha)
    remote_path = f"verify-logs/run-{run_id}-{short_sha}.log"
    url = f"https://api.github.com/repos/{repo}/contents/{remote_path}"
    get_code, existing = api_request("GET", f"{url}?ref={BRANCH}", token)
    body: dict = {
        "message": f"ci: verify failure log for run {run_id} ({short_sha})",
        "content": base64.b64encode(content_bytes).decode("ascii"),
        "branch": BRANCH,
    }
    if get_code == 200 and "sha" in existing:
        body["sha"] = existing["sha"]

    put_code, _ = api_request("PUT", url, token, body)
    if put_code in (200, 201):
        print(f"已回传  verify 失败日志 -> {repo}@{BRANCH}:{remote_path}")
    else:
        print(f"警告  未能回传私有日志（HTTP {put_code}），请确认 PRIVATE_SOURCE_TOKEN 具有 Contents: write 权限。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))