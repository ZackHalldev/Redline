import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()


def sec_get(url):
    user_agent = os.environ.get("SEC_USER_AGENT")
    if not user_agent:
        raise RuntimeError('Set SEC_USER_AGENT in .env, like: SEC_USER_AGENT="Your Name you@email.com"')
    response = requests.get(url, headers={"User-Agent": user_agent}, timeout=20)
    response.raise_for_status()
    return response


def get_cik(ticker):
    companies = sec_get("https://www.sec.gov/files/company_tickers.json").json()
    for company in companies.values():
        if company["ticker"] == ticker.upper():
            return company["cik_str"]
    raise ValueError(f"Ticker not found: {ticker}")


def get_10k_filings(cik, count=2):
    data = sec_get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").json()
    recent = data["filings"]["recent"]
    filings = []
    for form, accession, filed, document in zip(
        recent["form"], recent["accessionNumber"], recent["filingDate"], recent["primaryDocument"]
    ):
        if form != "10-K":
            continue
        filings.append({
            "filed": filed,
            "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{document}",
        })
        if len(filings) == count:
            break
    return filings


if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    cik = get_cik(ticker)
    print(f"{ticker.upper()} CIK: {cik}")
    for filing in get_10k_filings(cik):
        print(f"  {filing['filed']}  {filing['url']}")