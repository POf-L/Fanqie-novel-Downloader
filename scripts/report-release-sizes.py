#!/usr/bin/env python3
"""Generate an idempotent Markdown asset size & selection table for a GitHub Release."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

START_MARKER = "<!-- FANQIE_SIZE_TABLE_START -->"
END_MARKER = "<!-- FANQIE_SIZE_TABLE_END -->"


def classify(name: str):
    low = name.lower()
    if low.endswith((".sig", ".txt", ".json")):
        return None
    if "windows-x64" in low or "x64-setup" in low:
        return ("Windows x64", "便携版（免安装）" if "portable" in low else "安装版（推荐）")
    if "windows-arm64" in low or "arm64-setup" in low:
        return ("Windows ARM64", "便携版（免安装）" if "portable" in low else "安装版（推荐）")
    if "linux" in low and ("amd64" in low or "x86_64" in low or "x64" in low):
        return ("Linux x64", "DEB（最小，推荐）" if low.endswith(".deb") else "AppImage（免安装，含媒体库）")
    if "linux" in low and ("arm64" in low or "aarch64" in low):
        return ("Linux ARM64", "DEB（最小，推荐）" if low.endswith(".deb") else "AppImage（免安装，含媒体库）")
    if "macos" in low or low.endswith(".dmg"):
        arch = "Apple Silicon (ARM64)" if ("aarch64" in low or "arm64" in low) else "Intel (x64)"
        return (f"macOS {arch}", "DMG 安装包" if low.endswith(".dmg") else "更新包")
    if low.endswith(".apk"):
        for abi in ("arm64-v8a", "armeabi-v7a", "x86_64", "universal"):
            if abi in low:
                note = "64位手机推荐（最小）" if abi == "arm64-v8a" else ("通用包（体积最大）" if abi == "universal" else abi)
                return (f"Android ({abi})", note)
        return ("Android", "APK 安装包")
    if low.endswith(".ipa"):
        return ("iOS ARM64", "无签名 IPA（侧载）")
    return ("其他", name)


def build_table(assets):
    rows = []
    for asset in assets:
        name = str(asset.get("name") or "")
        size = int(asset.get("size") or 0)
        info = classify(name)
        if not info or size <= 0:
            continue
        platform, note = info
        rows.append((platform, name, size / (1024 * 1024), note))
    rows.sort(key=lambda r: (r[0], r[2], r[1]))
    lines = [
        START_MARKER,
        "### 安装包体积与选型对照表",
        "",
        "> 提示：已启用前端瘦身与 Rust 体积优化（`opt-level = \"s\"` + `fat LTO` + 符号剥离）。按下方建议选择对应架构可获得最小安装包。",
        "",
        "| 平台 / 架构 | 文件名 | 大小 | 推荐说明 |",
        "| --- | --- | ---: | --- |",
    ]
    for platform, name, mb, note in rows:
        lines.append(f"| {platform} | `{name}` | {mb:.2f} MB | {note} |")
    lines.append(END_MARKER)
    return "\n".join(lines) + "\n"


def upsert_section(body: str, section: str) -> str:
    pattern = re.compile(re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER) + r"\n?", re.S)
    if pattern.search(body):
        return pattern.sub(section, body, count=1)
    return body.rstrip() + "\n\n" + section


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--update-release", action="store_true")
    args = parser.parse_args()

    raw = subprocess.check_output(
        ["gh", "release", "view", args.tag, "--repo", args.repo, "--json", "assets,body"],
        text=True,
    )
    data = json.loads(raw)
    assets = data.get("assets") or []
    section = build_table(assets)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n" + section + "\n")

    print(section)

    if args.update_release and assets:
        updated_body = upsert_section(str(data.get("body") or ""), section)
        body_file = Path("release-body-with-sizes.md")
        body_file.write_text(updated_body, encoding="utf-8")
        subprocess.check_call(
            ["gh", "release", "edit", args.tag, "--repo", args.repo, "--notes-file", str(body_file)]
        )


if __name__ == "__main__":
    sys.exit(main())