import difflib
import re
import sys

MIN_WORDS = 12
SAME = 0.95
SIMILAR = 0.6
SENTENCE_END = (".", ":", ";", "?", "!", "\u201d", '"')
PAGE_FOOTER = re.compile(r"\||\d\s*$")


def is_page_footer(line):
    return len(line.split()) <= 10 and bool(PAGE_FOOTER.search(line))


def paragraphs(section):
    lines = [line for line in section.split("\n") if not is_page_footer(line)]
    merged = []
    for i, line in enumerate(lines):
        next_line = lines[i + 1] if i + 1 < len(lines) else ""
        cut_off = merged and not merged[-1].endswith(SENTENCE_END)
        if cut_off and len(line.split()) <= 10 and not line[:1].islower() and next_line[:1].islower():
            continue
        if cut_off and line[:1].islower():
            merged[-1] += " " + line
        else:
            merged.append(line)
    return [p for p in merged if len(p.split()) >= MIN_WORDS]


def words(text):
    return re.sub(r"[^\w\s]", " ", text).lower().split()


def similarity(a, b):
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if matcher.real_quick_ratio() < SIMILAR or matcher.quick_ratio() < SIMILAR:
        return 0.0
    return matcher.ratio()


def diff_risk_factors(old_section, new_section):
    old = paragraphs(old_section)
    new = paragraphs(new_section)
    old_words = [words(p) for p in old]
    exact = {}
    for i, w in enumerate(old_words):
        exact.setdefault(" ".join(w), i)

    used = set()
    unchanged = 0
    leftovers = []
    for paragraph in new:
        i = exact.get(" ".join(words(paragraph)))
        if i is not None and i not in used:
            used.add(i)
            unchanged += 1
        else:
            leftovers.append(paragraph)

    added, modified = [], []
    for paragraph in leftovers:
        new_words = words(paragraph)
        best_i, best = None, 0.0
        for i, w in enumerate(old_words):
            if i not in used:
                score = similarity(new_words, w)
                if score > best:
                    best_i, best = i, score
        if best >= SAME:
            used.add(best_i)
            unchanged += 1
        elif best >= SIMILAR:
            used.add(best_i)
            modified.append({"old": old[best_i], "new": paragraph, "similarity": round(best, 2)})
        else:
            added.append(paragraph)

    removed = [p for i, p in enumerate(old) if i not in used]
    return {"unchanged": unchanged, "modified": modified, "added": added, "removed": removed}


if __name__ == "__main__":
    from redline.edgar import get_10k_filings, get_cik, sec_get
    from redline.extract import extract_risk_factors

    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    newer, older = get_10k_filings(get_cik(ticker), count=2)
    result = diff_risk_factors(
        extract_risk_factors(sec_get(older["url"]).text),
        extract_risk_factors(sec_get(newer["url"]).text),
    )
    print(f"{ticker.upper()} risk factors: {older['filed']} -> {newer['filed']}")
    print(f"  unchanged {result['unchanged']} | modified {len(result['modified'])} | "
          f"added {len(result['added'])} | removed {len(result['removed'])}")
    for paragraph in result["added"][:3]:
        print(f"\n+ ADDED: {paragraph[:300]}")
    for paragraph in result["removed"][:3]:
        print(f"\n- REMOVED: {paragraph[:300]}")
    for change in result["modified"][:2]:
        print(f"\n~ MODIFIED ({change['similarity']}): {change['new'][:300]}")