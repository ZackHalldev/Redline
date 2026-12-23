import re
import sys

from bs4 import BeautifulSoup

SEP = r"[\s.:\-\u2013\u2014]*"
START = re.compile(rf"item{SEP}1a{SEP}risk\s+factors", re.IGNORECASE)
END = re.compile(
    rf"item{SEP}1b{SEP}unresolved\s+staff\s+comments"
    rf"|item{SEP}1c{SEP}cybersecurity"
    rf"|item{SEP}2{SEP}properties",
    re.IGNORECASE,
)
BLOCK_TAGS = ["p", "div", "br", "li", "tr", "table", "h1", "h2", "h3", "h4", "h5", "h6"]
NOISE = re.compile(r"^(\d+|table of contents)$", re.IGNORECASE)
MIN_LENGTH = 5000


def html_to_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["script", "style", "ix:header"]):
        tag.decompose()
    for tag in soup.find_all(BLOCK_TAGS):
        tag.insert_after("\n")
    text = soup.get_text().replace("\xa0", " ")
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line and not NOISE.match(line))


def starts_line(text, index):
    return index == 0 or text[index - 1] == "\n"


def extract_risk_factors(html):
    text = html_to_text(html)
    best = ""
    for start in START.finditer(text):
        if not starts_line(text, start.start()):
            continue
        end = next((e for e in END.finditer(text, start.end()) if starts_line(text, e.start())), None)
        if end and end.start() - start.start() > len(best):
            best = text[start.start():end.start()].strip()
    if len(best) < MIN_LENGTH:
        raise ValueError(
            f"Risk Factors section not found or too short ({len(best):,} characters). "
            "This filing may incorporate it by reference or use a non-standard layout."
        )
    return best


if __name__ == "__main__":
    from redline.edgar import get_10k_filings, get_cik, sec_get

    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    latest = get_10k_filings(get_cik(ticker), count=1)[0]
    section = extract_risk_factors(sec_get(latest["url"]).text)
    print(f"{ticker.upper()} 10-K filed {latest['filed']}: {len(section):,} characters of risk factors\n")
    print(section[:600])
    print("\n...\n")
    print(section[-400:])