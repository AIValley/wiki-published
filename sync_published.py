#!/usr/bin/env python3
"""把 hemingway 成稿（md + published PDF）按 vault 归档到 AIValley/wiki-published。

用法：
    python3 sync_published.py                 # 同步 + 重建 README + commit + push
    python3 sync_published.py --dry-run       # 只打印将要同步的内容
    python3 sync_published.py --set 稿件.md=philosophy   # 修正某篇的归属并同步

目录结构：
    <repo>/<vault>/md/<name>.md
    <repo>/<vault>/pdf/<name>.pdf
    <repo>/vault_map.json      ← 文件名 → vault 的权威映射

归属判定顺序：vault_map.json 已有记录 → 按 md 里的 arXiv/DOI 在 /root/wikis/<vault>/ 里命中最多者
→ 默认 ai（并打印，方便 --set 修正）。

设计要点：
- 幂等：字节相同的文件跳过，不产生空提交；无变更直接退出 0。
- README 由实际文件生成（按 vault 分组）。
- 换归属时先删旧位置的文件，避免同一篇在两个目录下各留一份。
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

SRC = "/root/hermes-ws/output/hemingway"
DEFAULT_REPO = "/root/hermes-ws/wiki-published"
REMOTE = "https://github.com/AIValley/wiki-published.git"
WIKI_ROOT = "/root/wikis"
VAULT_ORDER = ["ai", "philosophy", "ontology", "web3", "low-carbon",
               "cross-border-investment", "global-market", "policy-regulation",
               "macro-economy-policy", "aero-economy", "trusted-data-space",
               "urban-renewal", "synthetic-biology", "wiki-common"]


def run(cmd, cwd=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        print(r.stdout + r.stderr, file=sys.stderr)
        raise SystemExit(f"命令失败：{' '.join(cmd)}")
    return r


def detect_vault(md_path):
    """按 arXiv/DOI 在哪个 vault 的 concepts 里命中最多来判归属。"""
    text = open(md_path, encoding="utf-8", errors="ignore").read()
    ids = set(re.findall(r"(?:arXiv[:\s]*)?(\d{4}\.\d{4,5})", text))
    ids |= set(re.findall(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", text))
    if not ids:
        return "ai", 0
    best, score = "ai", 0
    for v in VAULT_ORDER:
        d = os.path.join(WIKI_ROOT, v, "concepts")
        if not os.path.isdir(d):
            continue
        n = 0
        for x in list(ids)[:8]:
            out = run(["grep", "-rl", x, d]).stdout
            n += len(out.strip().split("\n")) if out.strip() else 0
        if n > score:
            best, score = v, n
    return best, score


def pdf_head_title(pdf_path):
    txt = run(["pdftotext", "-f", "1", "-l", "2", pdf_path, "-"]).stdout
    for line in (re.sub(r"\s+", " ", x.strip()) for x in txt.split("\n") if x.strip()):
        if line not in ("目录", "Contents") and len(line) >= 8:
            return line
    return ""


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
    m = re.search(r"Pages:\s+(\d+)", run(["pdfinfo", pdf_path]).stdout)
    return int(m.group(1)) if m else 0


def copy_if_changed(src, dst, dry=False):
    if os.path.exists(dst):
        if os.path.getsize(src) == os.path.getsize(dst) and \
                open(src, "rb").read() == open(dst, "rb").read():
            return False
    if dry:                      # --dry-run 必须零副作用：只报告，不落盘
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return True


def build_readme(repo, mapping, dry=False, excluded=frozenset()):
    groups = {}
    for pdf in sorted(glob.glob(os.path.join(repo, "*", "pdf", "*.pdf"))):
        vault = os.path.basename(os.path.dirname(os.path.dirname(pdf)))
        base = os.path.basename(pdf)
        stem = os.path.splitext(base)[0]
        mds = glob.glob(os.path.join(repo, vault, "md", "*.md"))
        md_path = os.path.join(repo, vault, "md", stem + ".md")
        if not os.path.exists(md_path):
            pt = pdf_head_title(pdf)
            hit = ""
            for m in mds:
                h = (re.search(r"^# (.+)$", open(m, encoding="utf-8", errors="ignore").read(), re.M) or [None, ""])[1]
                h = (h or "").strip()
                if h and (h == pt or h in pt or pt in h):
                    hit = m
                    break
            md_path = hit
        groups.setdefault(vault, []).append({
            "name": base,
            "title": title_of(pdf, md_path) if md_path else pdf_head_title(pdf) or stem,
            "pages": pages_of(pdf),
            "kb": round(os.path.getsize(pdf) / 1024),
        })
    total_pages = sum(p["pages"] for g in groups.values() for p in g)
    total_mb = sum(p["kb"] for g in groups.values() for p in g) / 1024
    out = ["# wiki-published\n",
           "Hermes 成稿归档，按 vault 分目录：`<vault>/md/` 是 Markdown 原件，`<vault>/pdf/` 是排版稿。"
           "生成源在本地 `/root/hermes-ws/output/hemingway/`。\n",
           f"**{len(groups)} 个 vault · {sum(len(g) for g in groups.values())} 篇 · "
           f"{total_pages} 页 · {total_mb:.1f} MB**　·　另有 "
           f"{len(glob.glob(os.path.join(repo, '*', 'md', '*.md')))} 份 Markdown\n",
           "归属记录在 [`vault_map.json`](vault_map.json)，由 `sync_published.py` 维护。\n"]
    for vault in [v for v in VAULT_ORDER if v in groups] + [v for v in groups if v not in VAULT_ORDER]:
        items = sorted(groups[vault], key=lambda r: r["name"])
        out += [f"## {vault}（{len(items)} 篇）\n", "| 文件 | 标题 | 页 | 大小 |", "|---|---|---|---|"]
        for r in items:
            out.append(f"| [`{r['name']}`]({vault}/pdf/{r['name']}) | {r['title']} | {r['pages']} | {r['kb']} KB |")
        out.append("")
    if excluded:
        out += [f"> `{'`、`'.join(sorted(excluded))}` 不在本库存副本：已有独立公开仓库，"
                "成稿随该 vault 一起维护。\n"]
    out += ["## 口径", "",
            "- 引用一律回一手源核对后才写入；分母、样本量、是否为潜力值等口径随正文附在每篇末尾。",
            "- 未发布 ≠ 终稿：数字与表述以文末「参考来源」标注的版本为准。",
            "- PDF 由 `mdpub` 从 Markdown 生成（A4，18mm 边距）。", ""]
    path = os.path.join(repo, "README.md")
    text = "\n".join(out)
    if os.path.exists(path) and open(path, encoding="utf-8").read() == text:
        return False
    if dry:
        return True
    open(path, "w", encoding="utf-8").write(text)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VAULT")
    a = ap.parse_args()
    repo = a.repo

    if not os.path.isdir(os.path.join(repo, ".git")):
        run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
        run(["git", "remote", "add", "origin", REMOTE], cwd=repo)
    run(["git", "config", "user.name", "AIValley"], cwd=repo)
    run(["git", "config", "user.email", "ai.valley@users.noreply.github.com"], cwd=repo)

    map_path = os.path.join(repo, "vault_map.json")
    mapping = json.load(open(map_path, encoding="utf-8")) if os.path.exists(map_path) else {}
    excluded = set(mapping.pop("_excluded", []))   # 已另有公开仓库的 vault，本库不再留副本
    for item in a.set:
        k, _, v = item.partition("=")
        mapping[os.path.basename(k)] = v.strip()

    changed, moved = [], []
    md_h1 = {}
    for md in sorted(glob.glob(os.path.join(SRC, "*.md"))):
        t = open(md, encoding="utf-8", errors="ignore").read()
        m = re.search(r"^# (.+)$", t, re.M)
        md_h1[os.path.basename(md)] = m.group(1).strip() if m else ""

    def pair_md(pdf_name):
        """PDF 与 md 的文件名不总是一致（早期稿带月份后缀），按 H1 与前缀回配。"""
        stem = os.path.splitext(pdf_name)[0]
        if stem + ".md" in md_h1:
            return stem + ".md"
        pt = pdf_head_title(os.path.join(SRC, "published", pdf_name))
        exact = [n for n, h in md_h1.items() if h and h == pt]
        if exact:
            return exact[0]
        loose = [n for n, h in md_h1.items() if h and (h in pt or pt in h)]
        if loose:
            return loose[0]
        pref = [n for n in md_h1 if n.startswith(stem) or stem.startswith(n[:-3])]
        return pref[0] if pref else ""

    # 1) md 先归位
    for md in sorted(glob.glob(os.path.join(SRC, "*.md"))):
        name = os.path.basename(md)
        if name not in mapping:
            vault, score = detect_vault(md)
            mapping[name] = vault
            print(f"  判定 {name} → {vault}（源命中 {score}）")
        if mapping[name] in excluded:
            continue
        if copy_if_changed(md, os.path.join(repo, mapping[name], "md", name), a.dry_run):
            changed.append(f"{mapping[name]}/md/{name}")

    # 2) pdf 按配对结果放进同一个 vault
    for pdf in sorted(glob.glob(os.path.join(SRC, "published", "*.pdf"))):
        pname = os.path.basename(pdf)
        md_name = pair_md(pname)
        if md_name and md_name in mapping:
            vault = mapping[md_name]
        elif md_name:
            vault, _ = detect_vault(os.path.join(SRC, md_name))
            mapping[md_name] = vault
        else:
            vault = "ai"
        if vault in excluded:
            continue
        if copy_if_changed(pdf, os.path.join(repo, vault, "pdf", pname), a.dry_run):
            changed.append(f"{vault}/pdf/{pname}")

    # 3) 清掉不在目标位置的文件（换归属 / 改名 / 旧结构残留）
    for sub in ("md", "pdf"):
        for f in glob.glob(os.path.join(repo, "*", sub, "*")):
            vault = os.path.basename(os.path.dirname(os.path.dirname(f)))
            base = os.path.basename(f)
            want = mapping.get(base) if sub == "md" else \
                next((mapping[m] for m in mapping
                      if os.path.splitext(m)[0] and pair_md(base) == m), None)
            if want != vault:
                if not a.dry_run:
                    os.remove(f)
                moved.append(f"{vault}/{sub}/{base} → {want or '删除'}")
    for stale in ("md", "pdf"):
        old = os.path.join(repo, stale)
        if os.path.isdir(old) and not a.dry_run and not os.listdir(old):
            os.rmdir(old)


    if not a.dry_run:
        out_map = dict(mapping)
        if excluded:
            out_map["_excluded"] = sorted(excluded)
        json.dump(out_map, open(map_path, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1, sort_keys=True)
    if build_readme(repo, mapping, a.dry_run, excluded):
        changed.append("README.md")

    print(f"变更 {len(changed)} 项" + (f"，迁移 {len(moved)} 项" if moved else ""))
    for c in (changed + moved)[:40]:
        print("  +", c)
    if not changed and not moved:
        print("无变更，跳过提交")
        return 0
    if a.dry_run:
        print("--dry-run：未提交")
        return 0

    n_pdf = len(glob.glob(os.path.join(repo, "*", "pdf", "*.pdf")))
    n_md = len(glob.glob(os.path.join(repo, "*", "md", "*.md")))
    run(["git", "add", "-A"], cwd=repo, check=True)
    msg = f"sync: 成稿 {n_pdf} PDF / {n_md} MD（按 vault 分目录）\n\n" + \
          "\n".join(f"- {c}" for c in (changed + moved)[:30])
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
