#!/usr/bin/env python3
"""自动识别并清除 Issue 评论/正文中的投毒与远程执行命令。

设计原则：
1. 剥离 Markdown 引用行（以 > 开头）后再匹配，避免误删引用恶意内容提醒他人的正常用户。
2. 跳过仓库拥有者、成员、协作者和 Bot 账号。
3. 所有外部正文只通过 GitHub API 读取，从不拼进 shell 命令。
4. 默认仅删除高置信度投毒评论；若配置了 MODERATION_BLOCK_TOKEN 则同时拉黑该账号。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})

# 仅匹配未引用正文中的高置信度远程执行 / 下载即执行 / 混淆投毒原语。
SPAM_RULES: list[tuple[str, re.Pattern[str]]] = [
    (
        "powershell_iex_remote",
        re.compile(
            r"\b(?:iex|invoke-expression)\b[^\n]{0,120}"
            r"\b(?:irm|iwr|invoke-restmethod|invoke-webrequest|downloadstring|net\.webclient)\b",
            re.I,
        ),
    ),
    (
        "powershell_remote_pipe_iex",
        re.compile(
            r"\b(?:irm|iwr|invoke-restmethod|invoke-webrequest)\b[^\n]{0,140}\|\s*(?:iex|invoke-expression)\b",
            re.I,
        ),
    ),
    (
        "powershell_irm_format_obfuscation",
        re.compile(
            r"\b(?:irm|iwr|invoke-restmethod|invoke-webrequest)\s*\(\s*[\"'][^\"']*\{0\}[^\"']*[\"']\s*-f\b",
            re.I,
        ),
    ),
    (
        "powershell_encoded_command",
        re.compile(
            r"\b(?:powershell|pwsh)(?:\.exe)?\b[^\n]{0,100}"
            r"(?:-(?:enc|encodedcommand)\b|-e\s+[A-Za-z0-9+/=]{24,})",
            re.I,
        ),
    ),
    (
        "shell_curl_wget_pipe",
        re.compile(
            r"\b(?:curl|wget)\b[^\n|]{0,180}\|\s*(?:sudo\s+)?(?:sh|bash|zsh|ash|dash|fish)\b",
            re.I,
        ),
    ),
    (
        "shell_subshell_fetch",
        re.compile(
            r"\b(?:bash|sh|zsh)\s+-c\s+[\"']?\s*\$\(\s*(?:curl|wget)\b",
            re.I,
        ),
    ),
    (
        "base64_decode_pipe_exec",
        re.compile(
            r"\bbase64\b[^\n|]{0,40}(?:-d|--decode)\b[^\n|]{0,120}\|\s*(?:sudo\s+)?(?:sh|bash|python3?|node)\b",
            re.I,
        ),
    ),
    (
        "windows_lolbin_url_exec",
        re.compile(
            r"\bcertutil(?:\.exe)?\b[^\n]{0,100}-urlcache\b"
            r"|\bmshta(?:\.exe)?\s+[\"']?https?://"
            r"|\brundll32(?:\.exe)?\b[^\n]{0,80}javascript:",
            re.I,
        ),
    ),
]


def strip_quoted_lines(text: str) -> str:
    """移除 Markdown 引用行，避免误判引用投毒内容提醒他人的回复。"""
    kept = []
    for line in (text or "").splitlines():
        if line.lstrip().startswith(">"):
            continue
        kept.append(line)
    return "\n".join(kept)


def detect_spam_rules(text: str) -> list[str]:
    """返回命中的高置信度投毒规则名称列表。"""
    cleaned = strip_quoted_lines(text)
    if not cleaned.strip():
        return []
    hits = []
    for name, pattern in SPAM_RULES:
        if pattern.search(cleaned):
            hits.append(name)
    return hits


def is_trusted_user(user: dict | None, association: str | None, repo_owner: str) -> bool:
    if not user:
        return True
    if user.get("type") == "Bot":
        return True
    login = (user.get("login") or "").strip()
    if repo_owner and login.lower() == repo_owner.lower():
        return True
    if (association or "").upper() in TRUSTED_ASSOCIATIONS:
        return True
    return False


def gh(
    *args: str,
    stdin: str | None = None,
    token: str | None = None,
) -> str:
    env = os.environ.copy()
    if token:
        env["GH_TOKEN"] = token
    result = subprocess.run(
        ["gh", *args],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"gh {args[0]} 失败")
    return result.stdout


def append_summary(lines: Iterable[str]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if not summary_path:
        return
    with Path(summary_path).open("a", encoding="utf-8") as fh:
        for line in lines:
            fh.write(line + "\n")


def try_block_user(login: str, dry_run: bool) -> str:
    if not login:
        return "skipped (empty login)"
    block_token = os.environ.get("MODERATION_BLOCK_TOKEN", "").strip()
    if not block_token:
        return "skipped (MODERATION_BLOCK_TOKEN 未配置)"
    if dry_run:
        return f"dry-run: would block @{login}"
    try:
        gh("api", "-X", "PUT", f"user/blocks/{login}", token=block_token)
        return f"blocked @{login}"
    except Exception as exc:
        return f"block failed: {exc}"


def handle_comment(repo: str, comment_id: str, dry_run: bool) -> int:
    owner = repo.split("/", 1)[0]
    comment = json.loads(gh("api", f"repos/{repo}/issues/comments/{comment_id}"))
    user = comment.get("user") or {}
    login = user.get("login", "")
    association = comment.get("author_association") or ""

    if is_trusted_user(user, association, owner):
        print(f"跳过受信任账号：{login} ({association})")
        return 0

    hits = detect_spam_rules(comment.get("body") or "")
    if not hits:
        print(f"评论 {comment_id} 未命中投毒规则")
        return 0

    print(f"命中投毒规则：{hits}，评论 {comment_id}，作者 @{login}")
    if dry_run:
        block_status = try_block_user(login, dry_run=True)
        append_summary([
            "### 投毒检测（dry-run）",
            f"- 评论 ID：`{comment_id}`",
            f"- 作者：`@{login}`",
            f"- 命中规则：`{', '.join(hits)}`",
            f"- 动作：未执行删除；拉黑={block_status}",
        ])
        return 0

    gh("api", "-X", "DELETE", f"repos/{repo}/issues/comments/{comment_id}")
    block_status = try_block_user(login, dry_run=False)
    append_summary([
        "### 已清除投毒评论",
        f"- 评论 ID：`{comment_id}`",
        f"- 作者：`@{login}`",
        f"- 命中规则：`{', '.join(hits)}`",
        f"- 拉黑状态：{block_status}",
    ])
    print(f"已删除投毒评论 {comment_id}；拉黑状态：{block_status}")
    return 0


def handle_issue(repo: str, issue_number: str, dry_run: bool) -> int:
    owner = repo.split("/", 1)[0]
    issue = json.loads(gh("api", f"repos/{repo}/issues/{issue_number}"))
    if issue.get("pull_request"):
        print(f"跳过 PR #{issue_number}")
        return 0

    user = issue.get("user") or {}
    login = user.get("login", "")
    association = issue.get("author_association") or ""
    if is_trusted_user(user, association, owner):
        print(f"跳过受信任账号：{login} ({association})")
        return 0

    combined = f"{issue.get('title') or ''}\n{issue.get('body') or ''}"
    hits = detect_spam_rules(combined)
    if not hits:
        print(f"Issue #{issue_number} 未命中投毒规则")
        return 0

    print(f"命中投毒规则：{hits}，Issue #{issue_number}，作者 @{login}")
    if dry_run:
        block_status = try_block_user(login, dry_run=True)
        append_summary([
            "### 投毒 Issue 检测（dry-run）",
            f"- Issue：`#{issue_number}`",
            f"- 作者：`@{login}`",
            f"- 命中规则：`{', '.join(hits)}`",
            f"- 动作：未执行关闭/锁定；拉黑={block_status}",
        ])
        return 0

    # 创建 spam 标签（已存在则忽略）
    subprocess.run(
        ["gh", "label", "create", "spam", "--color", "B60205", "--description", "恶意命令或投毒内容"],
        capture_output=True,
        text=True,
        check=False,
    )
    gh(
        "api", "-X", "POST", f"repos/{repo}/issues/{issue_number}/labels",
        "--input", "-", stdin=json.dumps({"labels": ["spam"]}, ensure_ascii=False),
    )
    gh(
        "api", "-X", "PATCH", f"repos/{repo}/issues/{issue_number}",
        "--input", "-", stdin=json.dumps({"state": "closed", "state_reason": "not_planned"}),
    )
    gh(
        "api", "-X", "PUT", f"repos/{repo}/issues/{issue_number}/lock",
        "--input", "-", stdin=json.dumps({"lock_reason": "spam"}),
    )
    block_status = try_block_user(login, dry_run=False)
    append_summary([
        "### 已处置投毒 Issue",
        f"- Issue：`#{issue_number}`",
        f"- 作者：`@{login}`",
        f"- 命中规则：`{', '.join(hits)}`",
        f"- 动作：已加 `spam` 标签、关闭为 not_planned 并锁定（spam）",
        f"- 拉黑状态：{block_status}",
    ])
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="自动识别并清除 Issue 评论/正文中的投毒命令")
    parser.add_argument("--dry-run", action="store_true", help="仅检测不执行写操作")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_comment = sub.add_parser("comment")
    p_comment.add_argument("--comment-id", required=True)

    p_issue = sub.add_parser("issue")
    p_issue.add_argument("--issue", required=True)

    args = parser.parse_args(argv)
    repo = os.environ.get("GH_REPO", os.environ.get("GITHUB_REPOSITORY", "")).strip()
    if not repo:
        print("缺少 GH_REPO 环境变量", file=sys.stderr)
        return 2

    if args.cmd == "comment":
        return handle_comment(repo, args.comment_id, args.dry_run)
    return handle_issue(repo, args.issue, args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
