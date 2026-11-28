"""Concatenate the project documents into one standalone markdown file.

Output: docs/PROJECT_DOC.md  (single file with README + spec + report + device table)
Run by CI after every push so the repository always carries one complete doc.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PARTS = [
    ("README.md", 1),                 # demote its headings by one level
    ("docs/spec.md", 2),
    ("docs/design_report.md", 2),
    ("results/device_table.md", 3),
]
HEAD = {
    "README.md": "部分一　项目说明",
    "docs/spec.md": "部分二　规格书与测量定义",
    "docs/design_report.md": "部分三　设计报告",
    "results/device_table.md": "部分四　器件工作点表",
}


def demote(text, levels):
    """Push every markdown heading down by `levels` (# -> ####).
    Lines inside fenced code blocks are left untouched.
    """
    out, fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append(line)
            continue
        if not fence:
            m = re.match(r"^(#{1,6})\s+", line)
            if m:
                n = min(len(m.group(1)) + levels, 6)
                line = "#" * n + line[len(m.group(1)):]
        out.append(line)
    return "\n".join(out)


def main():
    chunks = [
        "# 两级米勒补偿 CMOS 运算放大器　完整项目文档",
        "",
        "> 本文件由 `scripts/build_doc.py` 自动拼合，是仓库与飞书同步的唯一完整版本；",
        "> 单独看各部分也可以三角：`README.md`、`docs/spec.md`、`docs/design_report.md`、`results/device_table.md`。",
        "",
    ]
    for rel, levels in PARTS:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        with open(path) as fh:
            body = demote(fh.read().strip(), levels)
        body = body.replace("../results/figures/", "../results/figures/")
        chunks += [f"## {HEAD[rel]}", "", body, "", "---", ""]

    out_path = os.path.join(ROOT, "docs", "PROJECT_DOC.md")
    with open(out_path, "w") as fh:
        fh.write("\n".join(chunks).rstrip() + "\n")
    print(f"wrote {out_path} ({os.path.getsize(out_path)} bytes)")


if __name__ == "__main__":
    main()
