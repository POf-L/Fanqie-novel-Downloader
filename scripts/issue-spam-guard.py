#!/usr/bin/env python3
"""自动识别并原地脱敏 Issue 评论/正文中的疑似投毒命令。

设计原则：
1. 不删除评论、不关闭/锁定 Issue、不拉黑任何用户——防止误判误伤正常用户。
2. 仅对未引用的普通行（不以 > 开头）按行匹配，将命中的疑似恶意命令整行替换为安全提示占位文本。
3. 跳过仓库拥有者、成员、协作者和 Bot 账号。
4. 所有外部正文只通过 GitHub API 读取，从不拼进 shell 命令。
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
REDACTION_TEXT = "[已自动移除疑似恶意/远程执行命令，防止误执行；如系误判请联系维护者恢复]"

# 仅匹配未引用行中的高置信度远程执行 / 下载即执行 / 混淆投毒原语。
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


def redact_suspicious_commands(text: str) -> tuple[str, list[str]]:
    """逐行检测并原地替换命中的疑似恶意命令。

    Markdown 引用行（以 > 开头）跳过不处理，避免误改引用提醒他人的回复。
    返回 (替换后的文本, 命中的规则名称去重排序列表)。
    """
    if not text:
        return text, []

    hits: set[str] = set()
    lines = text.splitlines(keepends=True)
    output: list[str] = []

    for raw_line in lines:
        if raw_line.endswith("\r\n"):
            line, ending = raw_line[:-2], "\r\n"
        elif raw_line.endswith("\n"):
            line, ending = raw_line[:-1], "\n"
        else:
            line, ending = raw_line, ""

        if line.lstrip().startswith(">") or REDACTION_TEXT in line:
            output.append(raw_line)
            continue

        matched = [name for name, pattern in SPAM_RULES if pattern.search(line)]
        if matched:
            hits.update(matched)
            output.append(f"{REDACTION_TEXT}{ending}")
        else:
            output.append(raw_line)

    return "".join(output), sorted(hits)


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


def gh(*args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["gh", *args],
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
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


def handle_comment(repo: str, comment_id: str, dry_run: bool) -> int:
    owner = repo.split("/", 1)[0]
    comment = json.loads(gh("api", f"repos/{repo}/issues/comments/{comment_id}"))
    user = comment.get("user") or {}
    login = user.get("login", "")
    association = comment.get("author_association") or ""

    if is_trusted_user(user, association, owner):
        print(f"跳过受信任账号：{login} ({association})")
        return 0

    original = comment.get("body") or ""
    sanitized, hits = redact_suspicious_commands(original)
    if not hits or sanitized == original:
        print(f"评论 {comment_id} 未命中疑似恶意命令")
        return 0

    print(f"命中疑似恶意命令：{hits}，评论 {comment_id}，作者 @{login}")
    if dry_run:
        append_summary([
            "### 疑似投毒命令检测（dry-run）",
            f"- 评论 ID：`{comment_id}`",
            f"- 作者：`@{login}`",
            f"- 命中规则：`{', '.join(hits)}`",
            "- 动作：未执行修改（dry-run）；不删评论、不拉黑用户",
        ])
        return 0

    gh(
        "api",
        "-X",
        "PATCH",
        f"repos/{repo}/issues/comments/{comment_id}",
        "--input",
        "-",
        stdin=json.dumps({"body": sanitized}, ensure_ascii=False),
    )
    append_summary([
        "### 已原地替换疑似投毒命令",
        f"- 评论 ID：`{comment_id}`",
        f"- 作者：`@{login}`",
        f"- 命中规则：`{', '.join(hits)}`",
        "- 动作：仅替换命令行内容为安全提示；保留评论且未拉黑用户",
    ])
    print(f"已原地替换评论 {comment_id} 中的疑似恶意命令（保留评论，未拉黑用户）")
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

    original = issue.get("body") or ""
    sanitized, hits = redact_suspicious_commands(original)
    if not hits or sanitized == original:
        print(f"Issue #{issue_number} 正文未命中疑似恶意命令")
        return 0

    print(f"命中疑似恶意命令：{hits}，Issue #{issue_number}，作者 @{login}")
    if dry_run:
        append_summary([
            "### 疑似投毒命令检测（dry-run）",
            f"- Issue：`#{issue_number}`",
            f"- 作者：`@{login}`",
            f"- 命中规则：`{', '.join(hits)}`",
            "- 动作：未执行修改（dry-run）；不关闭/锁定 Issue、不拉黑用户",
        ])
        return 0

    gh(
        "api",
        "-X",
        "PATCH",
        f"repos/{repo}/issues/{issue_number}",
        "--input",
        "-",
        stdin=json.dumps({"body": sanitized}, ensure_ascii=False),
    )
    append_summary([
        "### 已原地替换 Issue 正文中的疑似投毒命令",
        f"- Issue：`#{issue_number}`",
        f"- 作者：`@{login}`",
        f"- 命中规则：`{', '.join(hits)}`",
        "- 动作：仅替换命令行内容为安全提示；未关闭/锁定 Issue、未拉黑用户",
    ])
    print(f"已原地替换 Issue #{issue_number} 正文中的疑似恶意命令（未关闭/锁定，未拉黑用户）")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="自动识别并原地替换 Issue 评论/正文中的疑似投毒命令")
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
