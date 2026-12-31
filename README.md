# FINSIGHT

**AI-Powered SEC Filing Research & Financial Analysis Terminal**

**Live Application:** [FINSIGHT Research Terminal](https://finsight-terminal.streamlit.app/)

FINSIGHT is a Streamlit research workspace for analysing US-listed operating companies through SEC annual filings and structured SEC Company Facts data. It combines five-year financial analysis, filing exploration, risk screening and filing-grounded question answering.

## Coverage

This portfolio release is intentionally scoped to US-listed SEC reporting companies in the sectors exercised during validation:

- Technology and semiconductors
- E-commerce and cloud
- Retail and consumer businesses
- Healthcare and pharmaceuticals
- Industrial and manufacturing businesses

The current analytical model is designed for operating companies. Banks, insurers, broker-dealers and other financial institutions are outside the validated scope because their financial statements and key ratios require sector-specific treatment. A company with a financing subsidiary may still require additional interpretation at the consolidated level.

## Features

- **Overview:** latest fiscal-year financial snapshot and five-year context.
- **Financial Lab:** cash flow analysis, simplified free cash flow, balance-sheet checks and financial bridges.
- **Performance:** profitability, leverage, liquidity and cash-conversion ratios.
- **10-K Explorer:** extracted filing sections, searchable text and section summaries.
- **Risk Intelligence:** filing-based risk assessment with financial warning signals.
- **Ask FINSIGHT:** question answering grounded in the supplied SEC filing context and financial tables.
- **Data Quality:** SEC metric coverage, filing-section detection and source methodology.

## Data and methodology

- Company identity and annual filings are retrieved from SEC EDGAR.
- Structured financial facts are retrieved from the SEC Company Facts API.
- Filing text is extracted and divided into SEC item sections.
- Financial calculations are performed with Python, pandas and NumPy.
- Interactive charts are rendered with Apache ECharts through `streamlit-echarts`.
- Narrative analysis is generated with the Google Gemini API.

Financial metrics are extracted from standard US-GAAP / IFRS concepts where available. SEC filers can use company-specific tags or presentation choices that are not covered by a generic tag map. Where total liabilities are unavailable but same-year total assets and shareholders' equity are available, FINSIGHT derives liabilities as assets less equity. Where operating income is unavailable but reported revenue and total operating expenses are available, FINSIGHT derives operating income as revenue less operating expenses. These derived values should be checked against the original filing and are not represented as separately reported SEC facts. For Johnson & Johnson (CIK 200406), the application also calculates an operating subtotal for fiscal years 2023–2025 from revenue less cost of products sold, selling, general and administrative expense, research and development expense, and separately disclosed in-process R&D impairment. These JNJ values are calculated subtotals, not separately reported SEC Operating Income facts, and should be interpreted accordingly.

Simplified free cash flow is calculated as operating cash flow less the absolute value of capital expenditure. It is an analytical calculation, not necessarily the company's reported free-cash-flow measure. Ratios are only calculated when their inputs are available. Filing-section detection is heuristic and should be checked against the original 10-K, especially when the filing contains unusual headings or a complex table of contents.

AI outputs are research aids, not official company assessments or investment recommendations. They can omit context or misinterpret disclosures. Verify important statements and figures against the source filing.

## Local setup

1. Install Python 3.11 or newer.
2. Clone or download this repository.
3. Create and activate a virtual environment.
4. Install dependencies.
5. Create a `.env` file using `.env.example` and add your Gemini API key.
6. Run Streamlit.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add your Gemini API key
python -m streamlit run app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your Gemini API key
python -m streamlit run app.py
```

The SEC requires a descriptive User-Agent for automated access. The SEC User-Agent contact is configured in `modules/sec_client.py` and `modules/financials.py`. Replace it with a monitored contact address before public deployment if needed.

## Project structure

```text
10K-Analyzer/
├── app.py
├── modules/
│   ├── __init__.py
│   ├── ai_analysis.py
│   ├── filing_parser.py
│   ├── financials.py
│   └── sec_client.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Validation snapshot

The application was manually exercised across Apple, NVIDIA, Amazon, Walmart, Johnson & Johnson and Caterpillar, covering all seven application sections. Testing identified SEC tag-coverage gaps, filing-section boundary/detection issues and a company lookup issue that have informed this release's repairs. Manual validation is not a guarantee that every issuer or every metric will extract correctly.

## Disclaimer

FINSIGHT is an educational portfolio project. It is not investment advice, an accounting opinion, an audit tool or a substitute for reviewing SEC filings. Financial data and AI-generated analysis may be incomplete or inaccurate.
