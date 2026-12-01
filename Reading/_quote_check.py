#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quote_check.py — 驗證每題「文中依據」引嘅句子真係喺文章入面

文言／英文閱讀題最致命嘅錯：題目引用一句文章冇講嘅話做依據，
學生喺文中點搵都搵唔到，答案變成無根據。

用法：python3 quote_check.py Reading/*.md
"""
import glob
import re
import sys


def norm(s):
    """正規化：全半角統一、去引號、壓縮空白、英文轉小寫"""
    s = s.replace("「", "").replace("」", "").replace("『", "").replace("』", "")
    s = s.replace("“", "").replace("”", "").replace('"', "").replace("'", "")
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


def get_article(text):
    m = re.search(r"##\s*文章[^\n]*\n(.*?)\n##\s", text, re.S)
    return m.group(1) if m else ""


def get_blocks(text):
    parts = re.split(r"(?m)^### Q(\d+)（([^）]+)）\s*$", text)
    out = []
    for i in range((len(parts) - 1) // 3):
        num = parts[1 + i * 3]
        skill = parts[2 + i * 3]
        body = parts[3 + i * 3].split("\n## ")[0]
        out.append((num, skill, body))
    return out


def check(path):
    text = open(path, encoding="utf-8").read()
    art = norm(get_article(text))
    problems = []
    for num, skill, body in get_blocks(text):
        m = re.search(r"\*\*文中依據：\*\*\s*(.+)", body)
        if not m:
            problems.append((num, "缺文中依據", ""))
            continue
        basis = m.group(1)
        # 抽出引號內嘅原文（「…」 或 "…"）
        quotes = re.findall(r"[「“\"]([^」”\"]{8,})[」”\"]", basis)
        if not quotes:
            continue  # 冇引原文（可能係描述式依據），略過
        for q in quotes:
            nq = norm(q)
            if nq in art:
                continue          # 整句都在文中，最理想
            # 省略號分隔 → 逐段核對（引文常用「…」跳過中間）
            segs = [x for x in re.split(r"…+|\.\.\.", q) if norm(x)]
            missing = [x for x in segs if norm(x) not in art]
            # 只有「全部片段都搵唔到」才算真問題（部分對得上就係拼接引文）
            if segs and len(missing) == len(segs):
                longest = max(missing, key=lambda x: len(norm(x)))
                if len(norm(longest)) >= 12:
                    problems.append((num, "引用句唔在文章內", longest[:70]))
    return problems


def main(paths):
    total = 0
    for p in sorted(paths):
        if p.endswith("README.md"):
            continue
        probs = check(p)
        name = p.split("/")[-1]
        if probs:
            total += len(probs)
            print(f"❌ {name}")
            for num, kind, snippet in probs:
                print(f"   Q{num}: {kind}")
                if snippet:
                    print(f"        「{snippet}」")
        else:
            print(f"✅ {name}")
    print(f"\n總問題：{total}")
    return 1 if total else 0


if __name__ == "__main__":
    args = sys.argv[1:] or glob.glob("Reading/*.md")
    sys.exit(main(args))
