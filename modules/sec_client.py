"""SEC EDGAR company lookup and annual filing retrieval for FINSIGHT."""

import re
from functools import lru_cache

import requests

SEC_BASE_URL = "https://www.sec.gov"
DATA_BASE_URL = "https://data.sec.gov"
SEC_HEADERS = {
    "User-Agent": "FINSIGHT Research Contact hameedmbs78@gmail.com",
    "Accept-Encoding": "gzip, deflate",
}

_sec_session = requests.Session()
_sec_session.headers.update(SEC_HEADERS)


def get_headers(data_request=False):
    """Return SEC-compliant request headers."""
    headers = SEC_HEADERS.copy()
    if not data_request:
        headers["Host"] = "www.sec.gov"
    return headers


@lru_cache(maxsize=1)
def get_company_tickers():
    """Download SEC's official ticker-to-CIK directory."""
    url = f"{SEC_BASE_URL}/files/company_tickers.json"
    response = _sec_session.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def _normalize_name(value):
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())


def _search_sec_company(query):
    query = str(query or "").strip()
    if not query:
        return None

    companies = get_company_tickers()
    normalized = _normalize_name(query)
    query_upper = query.upper()

    exact_ticker = []
    exact_name = []
    partial_name = []

    for company in companies.values():
        ticker = str(company.get("ticker", "")).upper()
        name = str(company.get("title", ""))
        if ticker == query_upper:
            exact_ticker.append(company)
        elif _normalize_name(name) == normalized:
            exact_name.append(company)
        elif query_upper in name.upper():
            partial_name.append(company)

    matches = exact_ticker or exact_name or partial_name
    if not matches:
        return None

    # Prefer the closest company-name match when a query is not an exact ticker/name.
    company = min(matches, key=lambda item: len(str(item.get("title", ""))))
    return {
        "cik": str(company["cik_str"]).zfill(10),
        "name": company["title"],
        "ticker": company["ticker"],
        "source": "SEC",
        "exchange": "SEC EDGAR",
    }


def search_company(ticker):
    """Resolve a US-listed issuer exclusively through SEC company data."""
    if not ticker or not str(ticker).strip():
        return None
    try:
        return _search_sec_company(str(ticker).strip())
    except requests.RequestException as error:
        raise RuntimeError(
            f"SEC company search is temporarily unavailable: {error}"
        ) from error


def get_company_submissions(cik):
    cik = str(cik).strip().replace("CIK", "").zfill(10)
    url = f"{DATA_BASE_URL}/submissions/CIK{cik}.json"
    response = _sec_session.get(url, timeout=30)
    response.raise_for_status()
    return response.json()


def _get_sec_filings(company):
    submissions = get_company_submissions(company["cik"])
    recent = submissions.get("filings", {}).get("recent", {})
    accepted_forms = {"10-K", "20-F", "40-F"}
    filings = []

    forms = recent.get("form", [])
    for index, form in enumerate(forms):
        if form not in accepted_forms:
            continue
        accession = recent["accessionNumber"][index]
        document = recent["primaryDocument"][index]
        filing_url = (
            f"https://www.sec.gov/Archives/edgar/data/{int(company['cik'])}/"
            f"{accession.replace('-', '')}/{document}"
        )
        filings.append({
            "form": form,
            "filing_date": recent["filingDate"][index],
            "report_date": recent.get("reportDate", [""] * len(forms))[index],
            "accession_number": accession,
            "primary_document": document,
            "filing_url": filing_url,
        })

    if not filings:
        raise ValueError(
            f"No 10-K, 20-F or 40-F filing found for {company['name']}."
        )

    filings.sort(key=lambda item: item["filing_date"], reverse=True)
    return {
        "company": company,
        "latest_filing": filings[0],
        "previous_filings": filings[1:5],
    }


def get_latest_10k(ticker, company=None):
    """Retrieve the latest annual SEC filing for a resolved company."""
    if company is None:
        company = search_company(ticker)
    if not company:
        raise ValueError(f"US-listed company '{ticker}' was not found in SEC records.")
    if company.get("source") != "SEC" or not company.get("cik"):
        raise ValueError("This FINSIGHT release supports SEC reporting companies only.")
    return _get_sec_filings(company)


def download_filing(filing_url):
    """Download an SEC filing as text or preserve PDF/ZIP bytes."""
    if "sec.gov" not in str(filing_url).lower():
        raise ValueError("Only SEC EDGAR filing URLs are supported in this release.")
    response = _sec_session.get(filing_url, timeout=120)
    response.raise_for_status()
    content = response.content
    content_type = response.headers.get("Content-Type", "").lower()
    if content.startswith(b"%PDF") or content.startswith(b"PK"):
        return content
    if "pdf" in content_type or "zip" in content_type:
        return content
    return response.text


def get_10k_report(ticker, company=None):
    """Resolve and download the latest annual SEC filing."""
    result = get_latest_10k(ticker, company=company)
    filing_url = result["latest_filing"]["filing_url"]
    report_text = download_filing(filing_url)
    result["report_text"] = report_text
    result["report_length"] = len(report_text)
    return result
