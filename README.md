# Redline

Compares a company's last two 10-K filings and reports what changed in its Risk Factors, using Claude to separate real new risks from boilerplate edits.

Companies quietly update the Risk Factors section of their annual report when their real worries change. A well-known finance paper, *Lazy Prices* (Cohen, Malloy & Nguyen), found that companies that meaningfully change their 10-K language tend to underperform afterward. Redline makes those changes easy to see.

**Example:** [Nvidia, Feb 2025 vs Feb 2026](reports/NVDA-2026-02-25.md). It flags Nvidia's new warning that customers may struggle to secure "data centers, energy, and capital," and China moving from a possible risk to a market it was "effectively foreclosed" from.

## How it works

1. `edgar.py` looks up the company on SEC EDGAR and finds its two latest 10-K filings.
2. `extract.py` pulls out the Item 1A Risk Factors section from each filing's HTML.
3. `diff.py` splits both sections into paragraphs and labels each one unchanged, modified, added or removed.
4. `report.py` sends the changes to Claude Haiku 5.5 and writes a markdown report, with a change score (the % of paragraphs that are new or reworded) calculated in Python.

## Testing

- **Extraction:** tested on 61 real 10-Ks from 2007 to 2026. 56 extracted cleanly. The other 5 (Citigroup, Morgan Stanley, GE, Wells Fargo) use cross-reference layouts or put risk factors in a separate document, and Redline stops with a clear error instead of returning the wrong text.
- **Bug fixed:** the first version started at cross-references like "see Item 1A. Risk Factors" in the middle of a sentence. Fixed by requiring the heading to start its own line.
- **Bug fixed:** page breaks split paragraphs in half, which showed up as fake changes. Fixed by rejoining split paragraphs and dropping page footers.
- **Sanity check:** comparing a filing to itself returns 0 changes.

## Run it

```
git clone https://github.com/ZackHalldev/Redline.git
cd Redline
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your `ANTHROPIC_API_KEY` and an `SEC_USER_AGENT` with your name and email (the SEC requires it). Then:

```
python -m redline.report NVDA
```

## Limitations

- Filings that use cross-reference layouts or incorporate risk factors by reference aren't supported.
- A paragraph that keeps its opening but is heavily rewritten can show up as both removed and added.
- Quotes in the report come from Claude and haven't been checked automatically against the filing yet.

## Roadmap

- **Evals:** hand-check reports against the filings and measure how accurate the flagged changes and quotes are.
- **Mini Lazy Prices test:** compute change scores across a basket of companies and compare them with later stock returns.