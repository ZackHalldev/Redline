import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from redline.diff import diff_risk_factors
from redline.edgar import get_10k_filings, get_cik, sec_get
from redline.extract import extract_risk_factors

load_dotenv()

MODEL = "claude-haiku-5-5"
MAX_CHARS = 1500

SYSTEM_PROMPT = """You are an equity research analyst reviewing how a company's 10-K Risk Factors changed from one year to the next. You get the paragraphs that were added, removed and modified.

Write a short markdown report with these sections:
## Summary
2 to 3 sentences: the most important change and what it suggests about what the company is worried about.
## New risks that matter
Up to 5 bullets. Each names the risk in plain English and quotes a short phrase (under 15 words) from the filing.
## Risks dropped
Up to 3 bullets on removed risks and what their removal suggests.
## Notable rewording
Up to 3 bullets where a modified paragraph changed meaning, not just wording.
## Housekeeping
One sentence on changes that are only formatting, dates or legal boilerplate.

Rules:
- Use only the text given. Never invent facts or reasons.
- Separate real changes in risk from boilerplate edits. Most edits are boilerplate.
- If a paragraph shows up as both removed and added with the same opening, treat it as one rewritten risk.
- Plain language, no hype, no buy or sell advice. - Keep every bullet under 30 words. A short report that gets read beats a complete one that doesn't."""


def clip(text):
    return text if len(text) <= MAX_CHARS else text[:MAX_CHARS] + " [...]"


def build_prompt(ticker, older, newer, result):
    lines = [f"Company: {ticker}", f"Older 10-K filed {older['filed']}, newer 10-K filed {newer['filed']}", ""]
    lines.append("ADDED PARAGRAPHS:")
    lines += [f"- {clip(p)}" for p in result["added"]] or ["(none)"]
    lines.append("\nREMOVED PARAGRAPHS:")
    lines += [f"- {clip(p)}" for p in result["removed"]] or ["(none)"]
    lines.append("\nMODIFIED PARAGRAPHS (old, then new):")
    lines += [f"- OLD: {clip(c['old'])}\n  NEW: {clip(c['new'])}" for c in result["modified"]] or ["(none)"]
    return "\n".join(lines)


def change_score(result):
    total = result["unchanged"] + len(result["modified"]) + len(result["added"])
    return (len(result["modified"]) + len(result["added"])) / total * 100 if total else 0.0


def write_report(ticker):
    newer, older = get_10k_filings(get_cik(ticker), count=2)
    result = diff_risk_factors(
        extract_risk_factors(sec_get(older["url"]).text),
        extract_risk_factors(sec_get(newer["url"]).text),
    )
    message = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_prompt(ticker, older, newer, result)}],
    )
    analysis = "".join(block.text for block in message.content if block.type == "text")
    if not analysis:
        raise RuntimeError(f"Claude returned no text (stop_reason: {message.stop_reason})")
    header = (
        f"# {ticker} Risk Factor Changes\n\n"
        f"**Filings compared:** {older['filed']} → {newer['filed']}  \n"
        f"**Paragraphs:** {result['unchanged']} unchanged, {len(result['modified'])} modified, "
        f"{len(result['added'])} added, {len(result['removed'])} removed  \n"
        f"**Change score:** {change_score(result):.0f}% of this year's paragraphs are new or reworded\n\n"
    )
    return header + analysis, newer["filed"]


if __name__ == "__main__":
    ticker = (sys.argv[1] if len(sys.argv) > 1 else "AAPL").upper()
    report, filed = write_report(ticker)
    path = Path("reports") / f"{ticker}-{filed}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nSaved to {path}")