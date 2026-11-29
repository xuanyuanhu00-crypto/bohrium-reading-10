# -*- coding: utf-8 -*-
"""detect_sections.py - Detect section headings from pages.json.

Usage: python detect_sections.py <pages.json> <sections.json>
Heuristic, language-aware (EN + CN). Always verify the map against the
paper before trusting anchors; the script reports confidence hints.
Exit 0 always when io succeeds; 2 on usage/io error.
"""
import json, re, sys

NUMBERED = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+(\S.{1,90}?)\s*$")
KNOWN_EN = {
    "abstract", "introduction", "related work", "background",
    "methods", "method", "methodology", "materials and methods",
    "experimental", "experiments", "experimental section",
    "results", "results and discussion", "discussion",
    "conclusion", "conclusions", "acknowledgments", "acknowledgements",
    "references", "appendix", "supplementary material",
    "supporting information", "keywords", "highlights",
}
KNOWN_CN = ["摘要", "引言", "绪论", "相关工作", "实验方法", "实验部分",
            "结果与讨论", "结果", "讨论", "结论", "致谢", "参考文献", "附录"]
BAD_END = tuple(".,;:%)。，；：")


def classify_line(line):
    s = line.strip()
    if not s or len(s) > 95 or len(s) < 2:
        return None
    if s.endswith(BAD_END):
        return None
    m = NUMBERED.match(s)
    if m:
        num, title = m.group(1), m.group(2)
        if len(num.split(".")) > 4:
            return None
        if not re.search(r"[A-Za-z一-鿿]", title):
            return None
        numtok = len(re.findall(r"(?<!\S)[\d.,]+(?!\S)", title))
        if numtok >= 2:  # looks like a table row, not a heading
            return None
        return (num, title, num.count(".") + 1)
    low = s.lower().rstrip(":")
    if low in KNOWN_EN:
        return ("", s.rstrip(":"), 1)
    if s.rstrip("：") in KNOWN_CN:
        return ("", s.rstrip("："), 1)
    return None


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    with open(sys.argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    sections, seen_first = [], set()
    for p in doc["pages"]:
        for ln, line in enumerate(p["text"].splitlines()):
            hit = classify_line(line)
            if not hit:
                continue
            num, title, level = hit
            key = (num or title.lower())
            if key in seen_first:  # keep first occurrence (TOC repeats)
                continue
            seen_first.add(key)
            sections.append({"num": num, "title": title.strip(),
                             "level": level, "page": p["page"], "line": ln})
    out = {"source": doc.get("source"), "n_sections": len(sections),
           "sections": sections, "hints": []}
    if not sections:
        out["hints"].append("no headings detected; check PDF layout or scan status")
    pages_with = sorted({s["page"] for s in sections})
    out["hints"].append("heading pages: %s" % pages_with)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for s in sections:
        print("p.%-3d L%d %s %s" % (s["page"], s["level"],
                                    (s["num"] + " ") if s["num"] else "",
                                    s["title"]))
    print("total=%d" % len(sections))


if __name__ == "__main__":
    main()
