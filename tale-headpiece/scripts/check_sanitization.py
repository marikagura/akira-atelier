#!/usr/bin/env python3
"""去敏扫描：推之前跑一遍。

    python3 scripts/check_sanitization.py

扫全仓跟踪的文件（`git ls-files`），找形态上像真名、邮箱、本机绝对路径、凭据、
Co-Authored-By 署名行的地方。规则都是通用形态（正则），不把任何具体的真名、邮箱
写进这份脚本本身——脚本要是进了公开仓，它自己也不能变成一处泄密源。

本机专属的词（真实姓名、昵称）放一份不进 git 的 `.scrub-secrets.local`，一行一个，
脚本如果看到这个文件会额外按字面核对一遍；没有这份文件也能正常跑，只是少这一层。
退出码非零 = 有发现，适合接进 CI 或 pre-push 钩子。
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("本机绝对路径 (/Users/<name>)", re.compile(r"/Users/[A-Za-z0-9_.-]+")),
    ("本机绝对路径 (/home/<name>)", re.compile(r"/home/[A-Za-z0-9_.-]+")),
    ("Windows 用户路径", re.compile(r"[Cc]:\\Users\\[A-Za-z0-9_.-]+")),
    ("Co-Authored-By 署名行", re.compile(r"Co-Authored-By", re.IGNORECASE)),
    ("疑似 API / 私钥 token", re.compile(r"\b(sk-|ghp_|AKIA|xox[baprs]-)[A-Za-z0-9_-]{10,}")),
    ("疑似 PEM 私钥块", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]

# 跳过的路径（二进制、虚拟环境、依赖、本文件自己）
SKIP_DIRS = {".venv", "node_modules", "__pycache__", ".git"}
SKIP_SELF = {"scripts/check_sanitization.py"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".webp", ".json", ".ttf", ".otf"}


def tracked_files():
    try:
        out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        return [ROOT / p for p in out.splitlines() if p]
    except Exception:
        return [p for p in ROOT.rglob("*") if p.is_file() and not any(d in p.parts for d in SKIP_DIRS)]


def local_denylist():
    f = ROOT / ".scrub-secrets.local"
    if not f.exists():
        return []
    return [line.strip() for line in f.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def main():
    hits = []
    denylist = local_denylist()
    for path in tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        if rel in SKIP_SELF or path.suffix.lower() in BINARY_EXT:
            continue
        if any(d in path.parts for d in SKIP_DIRS):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, IsADirectoryError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pat in PATTERNS:
                if pat.search(line):
                    hits.append(f"{rel}:{lineno}  [{name}]  {line.strip()[:120]}")
            for word in denylist:
                if word and word in line:
                    hits.append(f"{rel}:{lineno}  [本机专属词]  {line.strip()[:120]}")

    if hits:
        print(f"发现 {len(hits)} 处可疑内容：\n")
        print("\n".join(hits))
        print("\n推之前把这些一一看过，确认不是真名/邮箱/本机路径/凭据再推。")
        return 1
    print("没发现可疑内容。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
