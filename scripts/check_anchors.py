# -*- coding: utf-8 -*-
"""check_anchors.py - Verify anchors & evidence quotes in a note file.

Usage: python check_anchors.py <notes.md> <pages.json> [sections.json]
Anchor syntax: [p.7] [p.7-8] [p.7 §5.1] [p.7 §5.1 ¶2]
Evidence quote: ｜引文："exact text from the PDF" (same line as the anchor)
Exit 0 = all quoted anchors verified; 1 = mismatch/not-found; 2 = usage/io.
"""
import json, re, sys

ANCHOR = re.compile(
    r"\[p\.(\d+)(?:\s*[-–]\s*(\d+))?(?:\s*§\s*([0-9.]+))?(?:\s*¶\s*(\d+))?\]")
QUOTE = re.compile(r"｜引文：[\"“](.+?)[\"”]\s*$")


def norm(s):
    return re.sub(r"[^0-9a-z一-鿿]", "", s.lower())


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    notes_path, pages_path = sys.argv[1], sys.argv[2]
    with open(notes_path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    with open(pages_path, encoding="utf-8") as f:
        doc = json.load(f)
    sec_nums = set()
    if len(sys.argv) > 3:
        try:
            with open(sys.argv[3], encoding="utf-8") as f:
                secs = json.load(f)
            sec_nums = {s["num"] for s in secs.get("sections", []) if s["num"]}
        except OSError:
            pass
    n_pages = doc["n_pages"]
    npages = {p["page"]: norm(p["text"]) for p in doc["pages"]}
    ok = bad = noquote = 0
    problems = []
    for ln, line in enumerate(lines, 1):
        for m in ANCHOR.finditer(line):
            p1 = int(m.group(1))
            p2 = int(m.group(2) or p1)
            sec = m.group(3)
            if p1 < 1 or p2 > n_pages or p2 < p1:
                bad += 1
                problems.append("L%d: page out of range [p.%s]" % (ln, m.group(1)))
                continue
            if sec and sec_nums and sec.rstrip(".") not in sec_nums:
                problems.append("L%d: section §%s not in detected map" % (ln, sec))
            qm = QUOTE.search(line)
            if not qm:
                noquote += 1
                continue
            q = norm(qm.group(1))
            if len(q) < 12:
                problems.append("L%d: quote too short to verify (<12 chars)" % ln)
                noquote += 1
                continue
            on_cited = any(q in npages.get(pg, "") for pg in range(p1, p2 + 1))
            if on_cited:
                ok += 1
            else:
                found = [pg for pg, t in npages.items() if q in t]
                if found:
                    bad += 1
                    problems.append(
                        "L%d: MISMATCH quote is on p.%s not p.%d" % (ln, found, p1))
                else:
                    bad += 1
                    problems.append(
                        "L%d: NOT FOUND quote absent from extracted text" % ln)
    skip = re.compile(r"^#{1,3}\s*(运行状态|题录|术语|Status|Meta)", re.I)
    skip_on = False
    unanchored = bullets = 0
    for line in lines:
        if line.startswith("#"):
            skip_on = bool(skip.match(line))
        if line.lstrip().startswith("- ") and not skip_on:
            bullets += 1
            if not ANCHOR.search(line):
                unanchored += 1
    print("anchors verified (quote on cited page): %d" % ok)
    print("anchors without quote (page-only, unverifiable by script): %d" % noquote)
    print("problematic anchors: %d" % bad)
    for p in problems:
        print("  " + p)
    print("content bullets: %d, without anchor: %d" % (bullets, unanchored))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
