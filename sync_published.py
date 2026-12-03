#!/usr/bin/env python3
"""把 hemingway 成稿（md + published PDF）同步到 AIValley/wiki-published 并推送。

用法：
    python3 sync_published.py                 # 同步 + 重新生成 README + commit + push
    python3 sync_published.py --dry-run       # 只打印将要同步的内容
    python3 sync_published.py --repo /path    # 指定本地仓库路径

设计要点：
- 幂等：已存在且字节相同的文件跳过，不产生空提交；无变更则直接退出 0。
- README 由实际文件生成，标题优先取 md 的 H1，回退到 PDF 首页首个 ≥8 字行。
- 先 push，失败时保留本地提交并返回非 0（不静默吞错）。
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

SRC = "/root/hermes-ws/output/hemingway"
DEFAULT_REPO = "/root/hermes-ws/wiki-published"
REMOTE = "https://github.com/AIValley/wiki-published.git"


def run(cmd, cwd=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(r.stdout + r.stderr, file=sys.stderr)
        raise SystemExit(f"命令失败：{' '.join(cmd)}")
    return r


def title_of(pdf_path, md_path):
    if os.path.exists(md_path):
        t = open(md_path, encoding="utf-8", errors="ignore").read()
        m = re.search(r"^# (.+)$", t, re.M)
        if m:
            return m.group(1).strip()
    txt = run(["pdftotext", "-f", "1", "-l", "2", pdf_path, "-"]).stdout
    for line in (re.sub(r"\s+", " ", x.strip()) for x in txt.split("\n") if x.strip()):
        if line not in ("目录", "Contents") and len(line) >= 8:
            return line
    return os.path.basename(pdf_path)


def pages_of(pdf_path):
    info = run(["pdfinfo", pdf_path]).stdout
    m = re.search(r"Pages:\s+(\d+)", info)
    return int(m.group(1)) if m else 0


def copy_if_changed(src, dst):
    if os.path.exists(dst) and os.path.getsize(src) == os.path.getsize(dst):
        if open(src, "rb").read() == open(dst, "rb").read():
            return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return True


def build_readme(repo):
    pdfs = sorted(glob.glob(os.path.join(repo, "pdf", "*.pdf")))
    mds = {os.path.basename(p): p for p in glob.glob(os.path.join(repo, "md", "*.md"))}
    rows = []
    for p in pdfs:
        b = os.path.basename(p)
        md = mds.get(b[:-4] + ".md", "")
        ym = re.search(r"(20\d\d-\d\d)", b)
        rows.append({
            "file": b, "title": title_of(p, md), "pages": pages_of(p),
            "ym": ym.group(1) if ym else "—", "kb": round(os.path.getsize(p) / 1024),
        })
    rows.sort(key=lambda r: (r["ym"], r["file"]))
    out = ["# wiki-published\n",
           "Hermes 成稿归档：Markdown 原件在 [`md/`](md/)，排版后的 PDF 在 [`pdf/`](pdf/)。"
           "生成源在本地 `/root/hermes-ws/output/hemingway/`。\n",
           f"**{len(rows)} 篇 · {sum(r['pages'] for r in rows)} 页 · "
           f"{sum(r['kb'] for r in rows) / 1024:.1f} MB**　·　另有 {len(mds)} 份 Markdown\n",
           "文件名里的日期为写作月份，`—` 表示早期稿件未标日期。\n",
           "| 文件 | 标题 | 页 | 大小 |", "|---|---|---|---|"]
    for r in rows:
        out.append(f"| [`{r['file']}`](pdf/{r['file']}) | {r['title']} | {r['pages']} | {r['kb']} KB |")
    out += ["", "## 口径", "",
            "- 引用一律回一手源核对后才写入；分母、样本量、是否为潜力值等口径随正文附在每篇末尾。",
            "- 未发布 ≠ 终稿：数字与表述以文末「参考来源」标注的版本为准。",
            "- PDF 由 `mdpub` 从 Markdown 生成（A4，18mm 边距）。", ""]
    path = os.path.join(repo, "README.md")
    text = "\n".join(out)
    if os.path.exists(path) and open(path, encoding="utf-8").read() == text:
        return False
    open(path, "w", encoding="utf-8").write(text)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    repo = a.repo

    if not os.path.isdir(os.path.join(repo, ".git")):
        run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
        run(["git", "remote", "add", "origin", REMOTE], cwd=repo)
    run(["git", "config", "user.name", "AIValley"], cwd=repo)
    run(["git", "config", "user.email", "ai.valley@users.noreply.github.com"], cwd=repo)

    changed = []
    for p in glob.glob(os.path.join(SRC, "*.md")):
        if copy_if_changed(p, os.path.join(repo, "md", os.path.basename(p))):
            changed.append("md/" + os.path.basename(p))
    for p in glob.glob(os.path.join(SRC, "published", "*.pdf")):
        if copy_if_changed(p, os.path.join(repo, "pdf", os.path.basename(p))):
            changed.append("pdf/" + os.path.basename(p))
    if build_readme(repo):
        changed.append("README.md")

    print(f"变更 {len(changed)} 项")
    for c in changed[:40]:
        print("  +", c)
    if not changed:
        print("无变更，跳过提交")
        return 0
    if a.dry_run:
        print("--dry-run：未提交")
        return 0

    n_pdf = len(glob.glob(os.path.join(repo, "pdf", "*.pdf")))
    n_md = len(glob.glob(os.path.join(repo, "md", "*.md")))
    run(["git", "add", "-A"], cwd=repo, check=True)
    msg = f"sync: 成稿 {n_pdf} PDF / {n_md} MD\n\n" + "\n".join(f"- {c}" for c in changed[:30])
    r = run(["git", "commit", "-q", "-m", msg], cwd=repo)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        return 1
    push = run(["git", "push", "-q", "origin", "HEAD:main"], cwd=repo)
    if push.returncode != 0:
        print("push 失败（本地提交已保留）：\n" + push.stderr, file=sys.stderr)
        return 1
    print(f"已推送：{n_pdf} PDF / {n_md} MD")
    return 0


if __name__ == "__main__":
    sys.exit(main())
