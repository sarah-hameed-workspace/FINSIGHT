import html
import inspect
import io
import json
import math
import re
import textwrap
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd
import streamlit as st
from streamlit_echarts import st_echarts, JsCode 

from modules.sec_client import search_company, get_10k_report
from modules.filing_parser import (
    extract_filing_text,
    extract_10k_sections,
    get_filing_statistics,
)
from modules.financials import (
    get_company_facts,
    extract_financials,
    financials_to_dataframe,
    calculate_financial_ratios,
    calculate_year_over_year_growth,
    get_metric_coverage,
)
from modules.ai_analysis import (
    analyze_filing,
    ask_filing_question,
    summarize_filing_section,
    generate_follow_up_questions,
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="FINSIGHT | 10-K Research Terminal",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# DESIGN SYSTEM
# =========================================================

COLORS = {
    "background": "#080B12",
    "panel": "#101725",
    "panel2": "#141E2D",
    "border": "#263349",
    "text": "#F1F5FC",
    "muted": "#91A0B7",
    "violet": "#A78BFA",
    "cyan": "#42D9F5",
    "blue": "#5685FF",
    "green": "#35D49A",
    "red": "#F07187",
    "amber": "#F4BD65",
}

CHART_COLORS = [
    COLORS["violet"],
    COLORS["cyan"],
    COLORS["green"],
    COLORS["blue"],
    COLORS["amber"],
    "#F07187",
]

NAVIGATION = [
    "Overview",
    "Financial Lab",
    "Performance",
    "10-K Explorer",
    "Risk Intelligence",
    "Ask FINSIGHT",
    "Data Quality",
]


# =========================================================
# CSS
# =========================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Inter:wght@400;500;600;700;800;900&display=swap');

    :root {
        color-scheme: dark;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 10% 0%, rgba(111,76,220,.10), transparent 34%),
            radial-gradient(ellipse at 90% 10%, rgba(36,174,211,.06), transparent 30%),
            #080B12;
        color: #F1F5FC;
    }

    [data-testid="stHeader"] {
        background: rgba(8,11,18,.88);
    }

    [data-testid="stToolbar"] {
        right: 1rem;
    }

    [data-testid="stSidebar"] {
        background: #0B101A;
        border-right: 1px solid #263349;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.2rem;
    }

    .block-container {
        max-width: 1600px;
        padding-top: 1.7rem;
        padding-bottom: 3rem;
    }

    h1, h2, h3, h4 {
        color: #F1F5FC !important;
        letter-spacing: -.035em;
    }

    p, li {
        color: #C4CFDE;
        line-height: 1.7;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(145deg,#121C2B,#0D1420);
        border: 1px solid #263349;
        border-radius: 13px;
        padding: 17px 18px;
        transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
        min-width: 0;
    }

    [data-testid="stMetric"]:hover {
        transform: scale(1.025);
        border-color: #8B70E8;
        box-shadow: 0 0 24px rgba(167,139,250,.12);
    }

    [data-testid="stMetricLabel"] {
        color: #91A0B7 !important;
        font-size: 11px !important;
        text-transform: uppercase;
        letter-spacing: .08em;
    }

    [data-testid="stMetricValue"] {
        color: #F5F7FC !important;
        font-size: clamp(19px,2vw,27px) !important;
        font-weight: 800 !important;
    }

    [data-testid="stMetricDelta"] {
        font-size: 12px !important;
    }

    .brand {
        display:flex;
        align-items:center;
        gap:12px;
        margin-bottom:28px;
    }

    .brand-mark {
        width:43px;
        height:43px;
        border-radius:13px;
        display:flex;
        align-items:center;
        justify-content:center;
        color:#FFFFFF;
        font-size:25px;
        background:linear-gradient(140deg,#8159E8,#25BFD8);
        box-shadow:0 0 25px rgba(133,94,232,.25);
    }

    .brand-name {
        font-size:21px;
        font-weight:900;
        letter-spacing:.12em;
        color:#FFFFFF;
    }

    .brand-sub {
        font-family:'DM Mono',monospace;
        font-size:8px;
        color:#8292AA;
        letter-spacing:.12em;
        margin-top:3px;
    }

    .eyebrow {
        font-family:'DM Mono',monospace;
        font-size:9px;
        letter-spacing:.16em;
        color:#A78BFA;
        text-transform:uppercase;
        margin-bottom:8px;
    }

    .hero {
        position:relative;
        overflow:hidden;
        background:
            radial-gradient(ellipse at 90% 0%,rgba(125,87,235,.22),transparent 42%),
            linear-gradient(135deg,#141D2E,#0D1420);
        border:1px solid #35415B;
        border-radius:18px;
        padding:28px;
        margin:12px 0 25px;
    }

    .hero-title {
        font-size:clamp(29px,4vw,43px);
        font-weight:900;
        line-height:1.13;
        letter-spacing:-.06em;
        color:#FFFFFF;
        overflow-wrap:anywhere;
    }

    .hero-sub {
        font-size:13px;
        color:#A9B7CA;
        max-width:680px;
        line-height:1.8;
        margin-top:13px;
    }

    .hero-status {
        margin-top:19px;
        color:#AAB8C9;
        font-family:'DM Mono',monospace;
        font-size:9px;
        letter-spacing:.12em;
    }

    .status-dot {
        display:inline-block;
        width:7px;
        height:7px;
        border-radius:50%;
        background:#35D49A;
        box-shadow:0 0 10px #35D49A;
        margin-right:7px;
    }

    .tag {
        display:inline-block;
        background:rgba(167,139,250,.12);
        color:#C5B5FF;
        border:1px solid rgba(167,139,250,.3);
        border-radius:6px;
        padding:5px 9px;
        font-family:'DM Mono',monospace;
        font-size:9px;
        letter-spacing:.08em;
    }

    .panel {
        background:linear-gradient(145deg,#121C2B,#0D1420);
        border:1px solid #263349;
        border-radius:13px;
        padding:19px;
        min-height:145px;
        transition:transform .2s ease,border-color .2s ease;
    }

    .panel:hover {
        transform:scale(1.02);
        border-color:#8269D7;
    }

    .panel-label {
        font-family:'DM Mono',monospace;
        font-size:9px;
        letter-spacing:.12em;
        color:#A78BFA;
    }

    .panel-value {
        font-size:21px;
        font-weight:800;
        margin-top:12px;
        color:#F5F7FC;
    }

    .panel-note {
        font-size:11px;
        line-height:1.7;
        color:#91A0B7;
        margin-top:9px;
    }

    .muted {
        color:#91A0B7;
        font-size:11px;
        line-height:1.8;
    }

    .section-heading {
        margin-top:27px;
        margin-bottom:15px;
    }

    .section-heading h2 {
        font-size:22px;
        font-weight:850;
        margin-bottom:3px;
    }

    .section-heading p {
        color:#91A0B7;
        font-size:12px;
        margin-top:0;
    }

    .risk-card {
        background:#111A28;
        border:1px solid #263349;
        border-radius:9px;
        padding:12px 15px;
        margin:7px 0;
        color:#CBD5E1;
        font-size:12px;
    }

    .footer {
        border-top:1px solid #263349;
        padding-top:17px;
        margin-top:45px;
        color:#64748B;
        font-family:'DM Mono',monospace;
        font-size:9px;
        line-height:1.8;
    }

    div.stButton > button,
    div.stDownloadButton > button {
        border-radius:9px;
        border:1px solid #6652A8;
        background:linear-gradient(110deg,#6545BA,#435DAD);
        color:white;
        font-weight:700;
        transition:all .2s ease;
    }

    div.stButton > button:hover,
    div.stDownloadButton > button:hover {
        border-color:#B5A0FF;
        box-shadow:0 0 20px rgba(167,139,250,.22);
        transform:translateY(-1px);
        color:white;
    }

    input, textarea {
        background:#111A28 !important;
        color:#F1F5FC !important;
    }

    [data-baseweb="select"] > div {
        background:#111A28;
        border-color:#35445B;
    }

    [data-testid="stDataFrame"] {
        border:1px solid #263349;
        border-radius:10px;
        overflow:hidden;
    }

    [data-testid="stExpander"] {
        border:1px solid #263349;
        border-radius:10px;
        background:#0E1623;
    }

    [data-testid="stChatMessage"] {
        border:1px solid #263349;
        border-radius:12px;
        background:#101725;
    }

    hr {
        border-color:#263349 !important;
    }

    .stRadio label {
        color:#B7C3D3 !important;
    }

    [data-testid="stSidebar"] .stRadio label {
        font-size:12px;
    }

    @media(max-width:800px) {
        .hero {padding:20px;}
        .block-container {padding-left:1rem;padding-right:1rem;}
    }
    .block-container {
    padding-top: 2.4rem !important;
    overflow-x: hidden !important;
}

[data-testid="stMetricLabel"] p {
    font-size: 10px !important;
    line-height: 1.25 !important;
    letter-spacing: .035em !important;
    white-space: normal !important;
    overflow-wrap: anywhere !important;
    margin-bottom: 3px !important;
}

[data-testid="stMetric"] {
    min-width: 0 !important;
    padding: 12px 10px !important;
}

.top-terminal-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    margin: 12px 0 22px;
    width: 100%;
}

.top-terminal-header-main {
    min-width: 0;
    flex: 1 1 320px;
}

.top-terminal-status {
    flex: 0 1 auto;
    max-width: 100%;
    white-space: normal;
    overflow-wrap: anywhere;
    text-align: right;
}
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# ACTIVE CURRENCY / DISPLAY HELPERS
# =========================================================

# SEC Company Facts values are raw USD amounts.
ACTIVE_SOURCE = "SEC"


def chart_scale(value):
    value = safe_float(value)
    if value is None:
        return None
    return value / 1e9


def chart_currency_symbol():
    return "$"


def chart_currency_suffix():
    return "B"


def chart_unit_name():
    return "USD billions"


def chart_axis_formatter():
    return f"{chart_currency_symbol()}{{value}}{chart_currency_suffix()}"


# =========================================================
# GENERAL HELPERS
# =========================================================

def html_escape(value):
    return html.escape(str(value or ""))


def safe_float(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def safe_num(value, default=0):
    result = safe_float(value)
    return result if result is not None else default


def money(value, decimals=2):
    value = safe_float(value)

    if value is None:
        return "—"

    sign = "−" if value < 0 else ""
    absolute = abs(value)

    if absolute >= 1e12:
        return f"{sign}${absolute / 1e12:.{decimals}f}T"
    if absolute >= 1e9:
        return f"{sign}${absolute / 1e9:.{decimals}f}B"
    if absolute >= 1e6:
        return f"{sign}${absolute / 1e6:.{decimals}f}M"
    if absolute >= 1e3:
        return f"{sign}${absolute / 1e3:.{decimals}f}K"

    return f"{sign}${absolute:,.{decimals}f}"


def signed_money(value):
    value = safe_float(value)

    if value is None:
        return "—"

    if value > 0:
        return f"+{money(value)}"
    if value < 0:
        return f"−{money(abs(value))}"

    return money(0)


def pct(value, decimals=1):
    value = safe_float(value)
    return "—" if value is None else f"{value:.{decimals}f}%"


def ratio(value):
    value = safe_float(value)
    return "—" if value is None else f"{value:.2f}x"


def get_value(df, year, column):
    if df is None or df.empty or column not in df.columns:
        return None

    try:
        year = int(year)
        if year not in df.index:
            return None

        return safe_float(df.loc[year, column])
    except (KeyError, TypeError, ValueError):
        return None


def safe_years(df):
    if df is None or df.empty:
        return []

    result = []

    for year in df.index:
        try:
            result.append(str(int(year)))
        except (TypeError, ValueError):
            result.append(str(year))

    return result


def get_series(df, column):
    if df is None or df.empty or column not in df.columns:
        return []

    return [
        safe_float(value)
        for value in df[column].tolist()
    ]


def chart_empty(message="The required financial data is unavailable."):
    st.info(message)


def section_header(title, subtitle=""):
    st.markdown(
        f"""
        <div class="section-heading">
            <h2>{html_escape(title)}</h2>
            <p>{html_escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def make_key(prefix, value):
    safe = re.sub(r"[^a-zA-Z0-9]+", "_", str(value))
    return f"{prefix}_{safe}"


# =========================================================
# ECHARTS HELPERS
# =========================================================

def chart_base():
    return {
        "backgroundColor": "transparent",
        "animation": True,
        "animationDuration": 650,
        "animationDurationUpdate": 450,
        "animationEasing": "cubicOut",
        "textStyle": {
            "fontFamily": "Inter, sans-serif",
            "color": "#AAB7C9",
        },
        "tooltip": {
            "trigger": "axis",
            "backgroundColor": "#111A28",
            "borderColor": "#53627A",
            "borderWidth": 1,
            "textStyle": {"color": "#F1F5FC"},
            "axisPointer": {
                "type": "cross",
                "crossStyle": {"color": "#A78BFA"},
            },
            "confine": True,
        },
    }


def axis_style():
    return {
        "axisLabel": {
            "color": "#AAB7C9",
            "fontSize": 10,
            "margin": 12,
        },
        "axisLine": {
            "lineStyle": {"color": "#35445B"}
        },
        "axisTick": {"show": False},
        "splitLine": {
            "show": True,
            "lineStyle": {
                "color": "rgba(91,111,143,.17)",
                "type": "dashed",
            },
        },
    }


def _prepare_echarts_options(value):
    if isinstance(value, dict):
        return {
            key: _prepare_echarts_options(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return [_prepare_echarts_options(item) for item in value]

    if isinstance(value, str) and re.match(r"^\s*function\s*\(", value):
        return JsCode(value)

    return value


def render_chart(options, height=360, key="chart"):
    prepared_options = _prepare_echarts_options(options)

    st_echarts(
        options=prepared_options,
        height=f"{height}px",
        key=key,
        events={},
    )

def make_line_series(name, values, color):
    return {
        "name": name,
        "type": "line",
        "data": [
            round(chart_scale(value), 4) if value is not None else None
            for value in values
        ],
        "smooth": 0.35,
        "connectNulls": False,
        "symbol": "circle",
        "symbolSize": 8,
        "showSymbol": True,
        "lineStyle": {
            "color": color,
            "width": 3,
        },
        "itemStyle": {
            "color": color,
            "borderColor": "#0B111D",
            "borderWidth": 2,
        },
        "emphasis": {
            "focus": "series",
            "scale": 1.5,
        },
    }


def calculate_enhanced_ratios(df):
    result = (
        calculate_financial_ratios(df).copy()
        if df is not None and not df.empty
        else pd.DataFrame()
    )

    if df is None or df.empty:
        return result

    result = result.reindex(df.index)

    def add_ratio(name, numerator, denominator, multiplier=100):
        if numerator not in df.columns or denominator not in df.columns:
            return

        n = pd.to_numeric(df[numerator], errors="coerce")
        d = pd.to_numeric(df[denominator], errors="coerce")
        result[name] = (n / d.replace(0, np.nan)) * multiplier

    add_ratio("ROE (%)", "Net Income", "Shareholders Equity")
    add_ratio("CapEx to Revenue (%)", "Capital Expenditure", "Revenue")

    if "Capital Expenditure" in df.columns and "Operating Cash Flow" in df.columns:
        capex = pd.to_numeric(
            df["Capital Expenditure"], errors="coerce"
        ).abs()
        ocf = pd.to_numeric(
            df["Operating Cash Flow"], errors="coerce"
        )
        result["FCF"] = ocf - capex

        if "Revenue" in df.columns:
            revenue = pd.to_numeric(df["Revenue"], errors="coerce")
            result["FCF Margin (%)"] = (
                result["FCF"] / revenue.replace(0, np.nan)
            ) * 100

        if "Net Income" in df.columns:
            net_income = pd.to_numeric(
                df["Net Income"], errors="coerce"
            )
            result["FCF Conversion (%)"] = (
                result["FCF"] / net_income.replace(0, np.nan)
            ) * 100

    if (
        "Operating Cash Flow" in df.columns
        and "Net Income" in df.columns
    ):
        ocf = pd.to_numeric(
            df["Operating Cash Flow"], errors="coerce"
        )
        net_income = pd.to_numeric(
            df["Net Income"], errors="coerce"
        )
        result["OCF to Net Income (x)"] = (
            ocf / net_income.replace(0, np.nan)
        )

    if (
        "Cash and Cash Equivalents" in df.columns
        and "Total Liabilities" in df.columns
    ):
        cash = pd.to_numeric(
            df["Cash and Cash Equivalents"], errors="coerce"
        )
        liabilities = pd.to_numeric(
            df["Total Liabilities"], errors="coerce"
        )
        result["Cash / Total Liabilities (%)"] = (
            cash / liabilities.replace(0, np.nan)
        ) * 100

    return result.replace([np.inf, -np.inf], np.nan)


def calculate_growth_safe(df):
    if df is None or df.empty:
        return pd.DataFrame()

    numeric = df.apply(pd.to_numeric, errors="coerce")
    growth = numeric.pct_change(fill_method=None) * 100

    return growth.replace([np.inf, -np.inf], np.nan)


def format_financial_table(df, billions=True):
    display = df.copy()

    for column in display.columns:
        if column in ("Basic EPS", "Diluted EPS"):
            symbol = "$"
            display[column] = pd.to_numeric(
                display[column], errors="coerce"
            ).map(
                lambda value: f"{symbol}{value:,.2f}"
                if pd.notna(value) else "—"
            )
        else:
            values = pd.to_numeric(
                display[column], errors="coerce"
            )
            if billions:
                display[column] = values.map(
                    lambda value: f"${value / 1e9:,.2f}B"
                    if pd.notna(value) else "—"
                )
            else:
                display[column] = values.map(
                    lambda value: money(value)
                    if pd.notna(value) else "—"
                )

    display.index = [str(int(y)) for y in display.index]
    display.index.name = "Fiscal Year"

    return display


# =========================================================
# DATA LOADING
# =========================================================

@st.cache_data(ttl=3600, show_spinner=False)
def load_company_data(ticker):

    ticker = str(ticker).strip().upper()

    if not ticker:
        raise ValueError("Enter a valid US-listed company ticker or name.")

    company = search_company(ticker)

    if not company:
        raise ValueError(
            f"US-listed company '{ticker}' could not be found in SEC company records."
        )

    # Reuse the company lookup so the filing client does not perform
    # a second, potentially different company search.
    report = get_10k_report(ticker, company=company)

    if not report:
        raise ValueError(
            "The company's annual report could not be retrieved."
        )

    if not isinstance(report, dict):
        raise ValueError("The filing service returned an unexpected report format.")

    # SEC filing response field names can vary by endpoint.
    report_text = ""
    for text_key in (
        "report_text",
        "full_text",
        "text",
        "content",
        "filing_text",
        "annual_report_text",
    ):
        candidate = report.get(text_key)
        if isinstance(candidate, (str, bytes)) and len(candidate.strip()) > 100:
            report_text = candidate
            break

    clean_text = extract_filing_text(report_text)

    if not clean_text:
        raise ValueError(
            "The annual report was retrieved, but readable filing text "
            "could not be extracted."
        )

    cik = company.get("cik")
    if not cik and isinstance(report.get("company"), dict):
        cik = report["company"].get("cik")

    source = "SEC"
    if not cik:
        raise ValueError(
            "This release supports US-listed SEC reporting companies only. "
            "The selected company does not have an SEC CIK."
        )

    currency = "USD"
    reporting_unit = "USD billions (display)"
    facts = get_company_facts(cik)
    if not facts:
        raise ValueError(
            "SEC Company Facts returned no financial data for this company."
        )

    financial_data = extract_financials(facts, years=5)
    financial_df = financials_to_dataframe(financial_data)

    if financial_df is None:
        financial_df = pd.DataFrame()

    if not isinstance(financial_df, pd.DataFrame):
        financial_df = pd.DataFrame(financial_df)

    if not financial_df.empty:
        financial_df.index = pd.to_numeric(
            financial_df.index,
            errors="coerce",
        )
        financial_df = financial_df[financial_df.index.notna()]
        financial_df.index = financial_df.index.astype(int)
        financial_df = financial_df.sort_index()
        financial_df = financial_df[~financial_df.index.duplicated(keep="last")]

        for column in financial_df.columns:
            financial_df[column] = pd.to_numeric(
                financial_df[column],
                errors="coerce",
            )

    ratios_df = calculate_financial_ratios(financial_df)
    growth_df = calculate_growth_safe(financial_df)
    coverage_df = get_metric_coverage(financial_data)
    enhanced_ratios = calculate_enhanced_ratios(financial_df)

    sections = extract_10k_sections(clean_text)
    statistics = get_filing_statistics(clean_text)

    return {
        "ticker": ticker,
        "company": company,
        "report": report,
        "financial_data": financial_data,
        "financial_df": financial_df,
        "ratios_df": ratios_df,
        "enhanced_ratios": enhanced_ratios,
        "growth_df": growth_df,
        "coverage_df": coverage_df,
        "clean_text": clean_text,
        "sections": sections,
        "statistics": statistics,
        "currency": currency,
        "reporting_unit": reporting_unit,
        "source": source,
    }


# =========================================================
# AI CALL ADAPTER
# =========================================================

def call_ai_function(func, context):
    """
    Maps available context to the installed AI function's
    actual parameter names. This keeps existing AI endpoints intact.
    """

    signature = inspect.signature(func)
    kwargs = {}

    aliases = {
        "filing_text": [
            "filing_text", "report_text", "text",
            "document_text", "full_text",
        ],
        "sections": ["sections", "filing_sections"],
        "company_name": ["company_name", "company", "name"],
        "financial_df": [
            "financial_df", "financial_data",
            "financials", "financial_table",
        ],
        "ratios_df": [
            "ratios_df", "ratios",
            "financial_ratios", "enhanced_ratios",
        ],
        "question": ["question", "user_question", "query"],
        "chat_history": ["chat_history", "history", "messages"],
        "section_name": [
            "section_name", "section_title", "title",
        ],
        "section_text": [
            "section_text", "text", "content",
        ],
        "answer": ["answer", "response"],
    }

    for context_key, names in aliases.items():
        for name in names:
            if name in signature.parameters and context_key in context:
                kwargs[name] = context[context_key]
                break

    if any(
        p.kind == inspect.Parameter.VAR_KEYWORD
        for p in signature.parameters.values()
    ):
        for key, value in context.items():
            kwargs.setdefault(key, value)

    return func(**kwargs)


def ai_currency_instruction():
    return (
        "\n\nResearch instructions: This is a US SEC issuer. "
        "Financial statement figures from SEC Company Facts are in USD raw units. "
        "Preserve original currencies for fines and foreign regulatory disclosures. "
        "Do not convert another currency unless the filing explicitly provides "
        "the conversion and date. Distinguish structured financial data from "
        "narrative disclosures. Cite the relevant filing item or date where "
        "available, and state when information is missing."
    )


# =========================================================
# FILING TEXT CLEANING
# =========================================================

def clean_section_text(raw_text):
    if not raw_text:
        return ""

    text = str(raw_text)
    text = text.replace("\xa0", " ")
    text = text.replace("\u200b", "")
    text = re.sub(r"[•▪●]", " ", text)
    text = re.sub(r"(?m)^\s*[·▪●•]+\s*", "", text)
    text = re.sub(r"(?m)^\s*,+\s*", "", text)
    text = re.sub(r"[ \t]+", " ", text)

    lines = [
        line.strip()
        for line in text.splitlines()
    ]

    output = []
    paragraph = []

    def flush():
        nonlocal paragraph
        if paragraph:
            joined = " ".join(paragraph)
            joined = re.sub(r"\s+", " ", joined)
            joined = re.sub(r"\s+([,.;:!?])", r"\1", joined)
            joined = re.sub(r"([,.;:!?]){2,}", r"\1", joined)
            joined = joined.strip(" ,")
            if joined:
                output.append(joined)
            paragraph = []

    for line in lines:
        if not line:
            flush()
            if output and output[-1] != "":
                output.append("")
            continue

        is_heading = (
            bool(re.match(r"(?i)^item\s+\d+[a-z]?\b", line))
            or (
                len(line) < 100
                and line.isupper()
                and len(line.split()) <= 12
            )
        )

        is_table_like = (
            line.count("$") >= 2
            or "\t" in line
            or len(re.findall(r"\d[\d,.]*", line)) >= 5
        )

        if is_heading or is_table_like:
            flush()
            output.append(line)
        else:
            if paragraph:
                previous = paragraph[-1]
                if previous.endswith((".", "?", "!", ":")):
                    paragraph.append(line)
                else:
                    paragraph.append(line)
            else:
                paragraph.append(line)

    flush()

    cleaned = "\n".join(output)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    return cleaned.strip()


def section_to_html(text, search_term=None):
    escaped = html.escape(text)

    if search_term:
        pattern = re.compile(
            re.escape(search_term),
            re.IGNORECASE,
        )
        escaped = pattern.sub(
            lambda match: (
                '<mark style="background:#7757BD;color:white;'
                'border-radius:3px;padding:1px 3px;">'
                + match.group(0)
                + "</mark>"
            ),
            escaped,
        )

    paragraphs = []

    for paragraph in escaped.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        if re.match(r"(?i)^item\s+\d+[a-z]?\b", paragraph):
            paragraphs.append(
                '<h3 style="color:#BCA9FF;margin-top:26px;'
                'font-size:17px;">'
                + paragraph
                + "</h3>"
            )
        else:
            paragraphs.append(
                '<p style="color:#CBD5E1;font-size:13px;'
                'line-height:1.9;margin:0 0 15px;">'
                + paragraph.replace("\n", "<br>")
                + "</p>"
            )

    return (
        '<div style="background:#0E1623;border:1px solid #263349;'
        'border-radius:12px;padding:24px;overflow-wrap:anywhere;">'
        + "".join(paragraphs)
        + "</div>"
    )


def create_pdf(title, content):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate,
        Paragraph,
        Spacer,
        PageBreak,
    )

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=19 * mm,
        leftMargin=19 * mm,
        topMargin=19 * mm,
        bottomMargin=19 * mm,
        title=title,
    )

    styles = getSampleStyleSheet()

    heading_style = ParagraphStyle(
        "FinsightTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=25,
        textColor=colors.HexColor("#34235E"),
        alignment=TA_LEFT,
        spaceAfter=15,
    )

    body_style = ParagraphStyle(
        "FinsightBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#253044"),
        spaceAfter=8,
        splitLongWords=True,
    )

    story = [
        Paragraph(escape(title), heading_style),
        Spacer(1, 5),
    ]

    for paragraph in content.split("\n"):
        line = paragraph.strip()

        if not line:
            story.append(Spacer(1, 5))
            continue

        story.append(
            Paragraph(
                escape(line).replace("&amp;", "&amp;"),
                body_style,
            )
        )

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#D5DCE8"))
        canvas.line(19 * mm, 14 * mm, 191 * mm, 14 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#7B8798"))
        canvas.drawString(
            19 * mm, 9 * mm,
            "FINSIGHT | COMPANY RESEARCH TERMINAL",
        )
        canvas.drawRightString(
            191 * mm, 9 * mm,
            f"Page {doc.page}",
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer,
    )

    return buffer.getvalue()


# =========================================================
# CHART: FINANCIAL TRENDS
# =========================================================

def chart_financial_trends(df):
    if df is None or df.empty:
        chart_empty()
        return

    metrics = [
        name for name in [
            "Revenue",
            "Operating Income",
            "Net Income",
            "Operating Cash Flow",
        ]
        if name in df.columns
    ]

    if not metrics:
        chart_empty()
        return

    selected = st.multiselect(
        "Financial metrics",
        metrics,
        default=metrics[:3],
        key="overview_trend_metrics",
    )

    if not selected:
        chart_empty("Select at least one metric.")
        return

    years = safe_years(df)

    series = []

    for index, metric in enumerate(selected):
        values = get_series(df, metric)

        series.append({
            "name": metric,
            "type": "line",
            "data": [
                round(chart_scale(value), 3) if value is not None else None
                for value in values
            ],
            "smooth": 0.35,
            "connectNulls": False,
            "symbol": "circle",
            "symbolSize": 8,
            "lineStyle": {
                "width": 3,
                "color": CHART_COLORS[index % len(CHART_COLORS)],
            },
            "itemStyle": {
                "color": CHART_COLORS[index % len(CHART_COLORS)],
            },
            "emphasis": {
                "focus": "series",
                "scale": 1.5,
            },
        })

    options = chart_base()
    options.update({
        "legend": {
            "top": 4,
            "textStyle": {"color": "#AAB7C9", "fontSize": 10},
        },
        "grid": {
            "left": "4%",
            "right": "4%",
            "top": "16%",
            "bottom": "10%",
            "containLabel": True,
        },
        "xAxis": {
            "type": "category",
            "data": years,
            "boundaryGap": False,
            **axis_style(),
        },
        "yAxis": {
            "type": "value",
            "name": chart_unit_name(),
            "axisLabel": {
                "color": "#91A0B7",
                "formatter": chart_axis_formatter(),
            },
            "splitLine": axis_style()["splitLine"],
        },
        "dataZoom": [
            {"type": "inside", "zoomOnMouseWheel": True},
        ],
        "series": series,
    })

    render_chart(options, 400, "financial_trends")


# =========================================================
# CHART: REVENUE GROWTH
# =========================================================

def chart_revenue_growth(df, growth):
    if df.empty or "Revenue" not in df.columns:
        chart_empty()
        return

    years = safe_years(df)

    revenue = [
        chart_scale(value) if value is not None else None
        for value in get_series(df, "Revenue")
    ]

    growth_values = (
        get_series(growth, "Revenue")
        if growth is not None and "Revenue" in growth.columns
        else [None] * len(years)
    )

    options = chart_base()
    options.update({
        "legend": {
            "top": 3,
            "textStyle": {"color": "#AAB7C9"},
        },
        "grid": {
            "left": "5%",
            "right": "7%",
            "top": "16%",
            "bottom": "10%",
            "containLabel": True,
        },
        "xAxis": {
            "type": "category",
            "data": years,
            **axis_style(),
        },
        "yAxis": [
            {
                "type": "value",
                "name": f"Revenue ({chart_unit_name()})",
                "axisLabel": {
                    "color": "#91A0B7",
                    "formatter": chart_axis_formatter(),
                },
                "splitLine": axis_style()["splitLine"],
            },
            {
                "type": "value",
                "name": "Growth (%)",
                "axisLabel": {
                    "color": "#91A0B7",
                    "formatter": "{value}%",
                },
                "splitLine": {"show": False},
            },
        ],
        "series": [
            {
                "name": "Revenue",
                "type": "bar",
                "yAxisIndex": 0,
                "data": revenue,
                "barMaxWidth": 35,
                "itemStyle": {
                    "color": COLORS["violet"],
                    "borderRadius": [5, 5, 0, 0],
                },
                "emphasis": {"focus": "series"},
            },
            {
                "name": "Revenue Growth",
                "type": "line",
                "yAxisIndex": 1,
                "data": growth_values,
                "smooth": True,
                "connectNulls": False,
                "symbolSize": 8,
                "lineStyle": {
                    "color": COLORS["cyan"],
                    "width": 3,
                },
                "itemStyle": {"color": COLORS["cyan"]},
            },
        ],
    })

    render_chart(options, 350, "revenue_growth_chart")


# =========================================================
# CHART: CASH FLOW WATERFALL
# =========================================================

def chart_cashflow_waterfall(df, year):
    ocf = get_value(df, year, "Operating Cash Flow")
    capex = get_value(df, year, "Capital Expenditure")

    if ocf is None or capex is None:
        chart_empty(
            "Operating Cash Flow and Capital Expenditure are required."
        )
        return

    capex = abs(capex)
    fcf = ocf - capex

    labels = [
        "Operating Cash Flow",
        "Capital Expenditure",
        "Simplified FCF",
    ]

    values = [
        chart_scale(ocf),
        -chart_scale(capex),
        chart_scale(fcf),
    ]

    colors = [
        COLORS["cyan"],
        COLORS["red"],
        COLORS["green"] if fcf >= 0 else COLORS["red"],
    ]

    options = chart_base()
    options.update({
        "grid": {
            "left": "5%",
            "right": "6%",
            "top": "12%",
            "bottom": "17%",
            "containLabel": True,
        },
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "backgroundColor": "#111A28",
            "borderColor": "#53627A",
            "textStyle": {"color": "#F1F5FC"},
            "formatter": (
                "function(params){"
                "let p=params[0];let v=p.value;"
                f"let s=v<0?'−{chart_currency_symbol()}':'{chart_currency_symbol()}';"
                f"return p.name+'<br/>'+s+Math.abs(v).toFixed(2)+'{chart_currency_suffix()}';"
                "}"
            ),
        },
        "xAxis": {
            "type": "category",
            "data": labels,
            "axisLabel": {
                "color": "#AAB7C9",
                "fontSize": 10,
                "interval": 0,
                "rotate": 0,
                "width": 110,
                "overflow": "break",
            },
            "axisLine": {"lineStyle": {"color": "#35445B"}},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {
                "color": "#91A0B7",
                "formatter": chart_axis_formatter(),
            },
            "splitLine": axis_style()["splitLine"],
        },
        "series": [{
            "type": "bar",
            "data": [
                {
                    "value": value,
                    "itemStyle": {
                        "color": color,
                        "borderRadius": [5, 5, 0, 0]
                        if value >= 0 else [0, 0, 5, 5],
                    },
                }
                for value, color in zip(values, colors)
            ],
            "barWidth": "42%",
            "label": {
                "show": True,
                "position": "top",
                "color": "#F1F5FC",
                "formatter": (
                    "function(p){let v=p.value;"
                    f"return (v<0?'−{chart_currency_symbol()}':'{chart_currency_symbol()}')"
                    f"+Math.abs(v).toFixed(2)+'{chart_currency_suffix()}';"
                    "}"
                ),
            },
            "emphasis": {"focus": "series"},
        }],
    })

    render_chart(options, 350, f"cashflow_waterfall_{year}")

    st.caption(
        f"Formula: {money(ocf)} Operating Cash Flow − "
        f"{money(capex)} Capital Expenditure = {money(fcf)} simplified FCF. "
        "This is a simplified cash flow calculation, not a complete "
        "cash flow statement."
    )


# =========================================================
# CHART: REVENUE TO NET INCOME BRIDGE
# =========================================================

def chart_revenue_bridge(df, year):
    revenue = get_value(df, year, "Revenue")
    cost = get_value(df, year, "Cost of Revenue")
    operating = get_value(df, year, "Operating Income")
    net_income = get_value(df, year, "Net Income")

    if revenue is None or net_income is None:
        chart_empty("Revenue and Net Income are required.")
        return

    if cost is None:
        chart_empty(
            "Cost of Revenue is unavailable. A complete revenue bridge "
            "cannot be constructed from the extracted data."
        )
        return

    gross_profit = revenue - abs(cost)

    if operating is None:
        chart_empty("Operating Income is unavailable.")
        return

    operating_residual = operating - gross_profit
    below_operating = net_income - operating

    labels = [
        "Revenue",
        "Cost of Revenue",
        "Gross Profit",
        "Operating expenses & other",
        "Operating Income",
        "Below operating income",
        "Net Income",
    ]

    values = [
        revenue,
        -abs(cost),
        gross_profit,
        operating_residual,
        operating,
        below_operating,
        net_income,
    ]

    options = chart_base()
    options.update({
        "grid": {
            "left": "5%",
            "right": "5%",
            "top": "12%",
            "bottom": "26%",
            "containLabel": True,
        },
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "formatter": (
                "function(params){let p=params[0];let v=p.value;"
                f"return p.name+'<br/>'+(v<0?'−{chart_currency_symbol()}':'{chart_currency_symbol()}')+"
                f"Math.abs(v).toFixed(2)+'{chart_currency_suffix()}';"
                "}"
            ),
        },
        "xAxis": {
            "type": "category",
            "data": labels,
            "axisLabel": {
                "color": "#AAB7C9",
                "fontSize": 9,
                "interval": 0,
                "rotate": 20,
                "width": 105,
                "overflow": "break",
            },
            "axisLine": {"lineStyle": {"color": "#35445B"}},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {
                "color": "#91A0B7",
                "formatter": chart_axis_formatter(),
            },
            "splitLine": axis_style()["splitLine"],
        },
        "series": [{
            "type": "bar",
            "barMaxWidth": 35,
            "data": [
                {
                    "value": chart_scale(value),
                    "itemStyle": {
                        "color": (
                            COLORS["green"]
                            if index in (0, 2, 4, 6)
                            else COLORS["red"]
                            if value < 0
                            else COLORS["cyan"]
                        ),
                        "borderRadius": [4, 4, 0, 0]
                        if value >= 0 else [0, 0, 4, 4],
                    },
                }
                for index, value in enumerate(values)
            ],
            "label": {
                "show": True,
                "position": "top",
                "fontSize": 9,
                "color": "#F1F5FC",
                "formatter": (
                    "function(p){let v=p.value;"
                    f"return (v<0?'−{chart_currency_symbol()}':'{chart_currency_symbol()}')"
                    f"+Math.abs(v).toFixed(1)+'{chart_currency_suffix()}';"
                    "}"
                ),
            },
        }],
    })

    render_chart(options, 400, f"revenue_bridge_{year}")

    st.caption(
        "Gross Profit = Revenue − Cost of Revenue. Operating expenses "
        "and other items are shown as the derived difference between "
        "Gross Profit and reported Operating Income. Below-operating "
        "items are the difference between Operating Income and Net Income. "
        "These residuals are not separately identified as R&D, SG&A, "
        "interest or tax."
    )


# =========================================================
# CHART: BALANCE SHEET TREEMAP
# =========================================================

def chart_balance_sheet(df, year):
    assets = get_value(df, year, "Total Assets")
    liabilities = get_value(df, year, "Total Liabilities")
    equity = get_value(df, year, "Shareholders Equity")
    cash = get_value(df, year, "Cash and Cash Equivalents")

    if assets is None or liabilities is None or equity is None:
        chart_empty(
            "Total Assets, Total Liabilities and Shareholders Equity are required."
        )
        return

    residual = assets - liabilities - equity

    reconciles = (
        liabilities >= 0
        and equity >= 0
        and abs(residual) <= max(abs(assets) * 0.015, 1_000_000 if ACTIVE_SOURCE == "SEC" else 0.01)
    )

    if reconciles:
        treemap_data = [{
            "name": "Total Assets",
            "value": chart_scale(assets),
            "itemStyle": {"color": "#263349"},
            "children": [
                {
                    "name": "Total Liabilities",
                    "value": chart_scale(liabilities),
                    "itemStyle": {"color": COLORS["violet"]},
                },
                {
                    "name": "Shareholders Equity",
                    "value": chart_scale(equity),
                    "itemStyle": {"color": COLORS["cyan"]},
                },
            ],
        }]

        reconciliation_note = (
            f"Liabilities + Equity = {money(liabilities + equity)}; "
            f"Total Assets = {money(assets)}; "
            f"residual difference = {money(residual)}."
        )
    else:
        treemap_data = [
            {
                "name": "Total Assets",
                "value": chart_scale(max(assets, 0)),
                "itemStyle": {"color": COLORS["blue"]},
            },
            {
                "name": "Total Liabilities",
                "value": chart_scale(max(liabilities, 0)),
                "itemStyle": {"color": COLORS["violet"]},
            },
            {
                "name": "Shareholders Equity",
                "value": chart_scale(max(equity, 0)),
                "itemStyle": {"color": COLORS["cyan"]},
            },
        ]

        reconciliation_note = (
            "The reported components do not reconcile closely enough "
            "for a parent-child decomposition. Figures are displayed "
            "as separate reported totals."
        )

    options = chart_base()
    options.update({
        "tooltip": {
            "trigger": "item",
            "backgroundColor": "#111A28",
            "borderColor": "#53627A",
            "textStyle": {"color": "#F1F5FC"},
            "formatter": (
                "function(p){return p.name+'<br/>Reported value: "
                f"{chart_currency_symbol()}'+Number(p.value).toFixed(2)+'{chart_currency_suffix()}';"
                "}"
            ),
        },
        "series": [{
            "type": "treemap",
            "data": treemap_data,
            "width": "96%",
            "height": "88%",
            "top": "5%",
            "breadcrumb": {"show": False},
            "roam": False,
            "nodeClick": False,
            "visibleMin": 1,
            "label": {
                "show": True,
                "formatter": "{b}",
                "color": "#FFFFFF",
                "fontSize": 12,
                "fontWeight": 700,
                "overflow": "break",
            },
            "upperLabel": {
                "show": True,
                "height": 25,
                "color": "#FFFFFF",
                "fontWeight": 700,
            },
            "itemStyle": {
                "borderColor": "#080B12",
                "borderWidth": 3,
                "gapWidth": 3,
                "borderRadius": 5,
            },
            "emphasis": {
                "itemStyle": {
                    "borderColor": "#FFFFFF",
                    "borderWidth": 2,
                },
            },
        }],
    })

    render_chart(options, 350, f"balance_treemap_{year}")

    st.caption(
        reconciliation_note + " "
        + (
            f"Cash and Cash Equivalents: {money(cash)}. "
            if cash is not None
            else "Cash and Cash Equivalents were not extracted. "
        )
        + "Cash is already included in Total Assets under normal "
        "balance-sheet presentation. It is not added again."
    )

def render_balance_sheet_check(df, year):
    assets = get_value(df, year, "Total Assets")
    liabilities = get_value(df, year, "Total Liabilities")
    equity = get_value(df, year, "Shareholders Equity")

    combined = (
        liabilities + equity
        if liabilities is not None and equity is not None
        else None
    )

    st.markdown("### Balance Sheet Check")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Assets", money(assets) if assets is not None else "—")
    c2.metric("Total Liabilities", money(liabilities) if liabilities is not None else "—")
    c3.metric("Shareholders Equity", money(equity) if equity is not None else "—")
    c4.metric("Liabilities + Equity", money(combined) if combined is not None else "—")

    if assets is not None and combined is not None:
        difference = assets - combined
        st.caption(
            f"Reconciliation difference (Assets − Liabilities − Equity): "
            f"{money(difference)}. Cash and cash equivalents are already "
            "included in Total Assets."
        )
    else:
        st.caption(
            "Reconciliation requires Total Assets, Total Liabilities and "
            "Shareholders Equity. Cash is already included in Total Assets."
        )

# =========================================================
# CHART: CASH FLOW SANKEY
# =========================================================

def chart_cashflow_sankey(df, year):
    ocf = get_value(df, year, "Operating Cash Flow")
    capex = get_value(df, year, "Capital Expenditure")

    if ocf is None or capex is None:
        chart_empty(
            "Operating Cash Flow and Capital Expenditure are required."
        )
        return

    capex = abs(capex)
    fcf = ocf - capex

    source_value = max(ocf, 0)
    capex_value = min(capex, source_value)
    residual_value = max(source_value - capex_value, 0)

    nodes = [
        {"name": "Operating Cash Flow"},
        {"name": "Capital Expenditure"},
        {"name": "Residual Operating Cash"},
    ]

    links = []

    if source_value > 0 and capex_value > 0:
        links.append({
            "source": "Operating Cash Flow",
            "target": "Capital Expenditure",
            "value": chart_scale(capex_value),
        })

    if source_value > 0 and residual_value > 0:
        links.append({
            "source": "Operating Cash Flow",
            "target": "Residual Operating Cash",
            "value": chart_scale(residual_value),
        })

    if not links:
        st.info(
            "A positive operating cash flow allocation cannot be "
            "represented as a Sankey diagram for this reporting year."
        )
    else:
        options = chart_base()
        options.update({
            "tooltip": {
                "trigger": "item",
                "backgroundColor": "#111A28",
                "borderColor": "#53627A",
                "textStyle": {"color": "#F1F5FC"},
                "formatter": (
                    "function(p){return p.name+'<br/>"
                    f"{chart_currency_symbol()}'+Number(p.value).toFixed(2)+'{chart_currency_suffix()}';"
                    "}"
                ),
            },
            "series": [{
                "type": "sankey",
                "data": nodes,
                "links": links,
                "left": "4%",
                "right": "15%",
                "top": "8%",
                "bottom": "8%",
                "nodeWidth": 18,
                "nodeGap": 25,
                "layoutIterations": 32,
                "emphasis": {"focus": "adjacency"},
                "lineStyle": {
                    "color": "gradient",
                    "curveness": .5,
                    "opacity": .42,
                },
                "label": {
                    "color": "#DDE5F1",
                    "fontSize": 11,
                },
                "itemStyle": {
                    "borderWidth": 1,
                    "borderColor": "#263349",
                },
            }],
        })

        render_chart(options, 340, f"cashflow_sankey_{year}")

    st.caption(
        f"Operating Cash Flow: {money(ocf)}. "
        f"CapEx: {money(capex)}. Simplified FCF: {money(fcf)}. "
        "This diagram models only extracted operating cash flow and "
        "capital expenditure, not the full cash flow statement."
    )


# =========================================================
# CHART: FINANCIAL HEALTH RADAR
# =========================================================

def chart_health_radar(df, ratios, year):
    if ratios is None or ratios.empty:
        chart_empty("Financial ratios were not available.")
        return

    available = {}

    for metric in [
        "Net Profit Margin (%)",
        "Operating Margin (%)",
        "ROE (%)",
        "FCF Margin (%)",
        "Equity to Assets (%)",
        "Liabilities to Assets (%)",
    ]:
        if metric in ratios.columns:
            value = get_value(ratios, year, metric)
            if value is not None:
                available[metric] = value

    profitability = [
        name for name in [
            "Net Profit Margin (%)",
            "Operating Margin (%)",
            "ROE (%)",
            "FCF Margin (%)",
        ]
        if name in available
    ]

    structure = [
        name for name in [
            "Equity to Assets (%)",
            "Liabilities to Assets (%)",
        ]
        if name in available
    ]

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Profitability profile**")

        if profitability:
            max_value = max(
                10,
                max(abs(available[name]) for name in profitability) * 1.25,
            )

            options = chart_base()
            options.update({
                "tooltip": {
                    "trigger": "item",
                    "formatter": (
                        "function(p){return p.name+'<br/>'+"
                        "p.value.map(v=>Number(v).toFixed(2)+'%').join('<br/>');}"
                    ),
                },
                "radar": {
                    "indicator": [
                        {
                            "name": name.replace(" (%)", ""),
                            "max": max_value,
                        }
                        for name in profitability
                    ],
                    "axisName": {
                        "color": "#AAB7C9",
                        "fontSize": 10,
                    },
                    "splitArea": {
                        "areaStyle": {
                            "color": [
                                "rgba(167,139,250,.02)",
                                "rgba(167,139,250,.05)",
                            ]
                        }
                    },
                    "splitLine": {
                        "lineStyle": {"color": "#35445B"}
                    },
                    "axisLine": {
                        "lineStyle": {"color": "#35445B"}
                    },
                },
                "series": [{
                    "type": "radar",
                    "data": [{
                        "value": [
                            available[name]
                            for name in profitability
                        ],
                        "name": "Profitability",
                        "areaStyle": {
                            "color": "rgba(167,139,250,.2)"
                        },
                        "lineStyle": {
                            "color": COLORS["violet"],
                            "width": 2,
                        },
                        "itemStyle": {
                            "color": COLORS["violet"]
                        },
                    }],
                }],
            })

            render_chart(options, 310, f"profit_radar_{year}")
        else:
            chart_empty("No profitability ratios available.")

    with col2:
        st.markdown("**Capital structure**")

        if structure:
            options = chart_base()
            options.update({
                "tooltip": {
                    "trigger": "axis",
                    "formatter": (
                        "function(p){return p.map(x=>x.name+': '+"
                        "Number(x.value).toFixed(2)+'%').join('<br/>');}"
                    ),
                },
                "xAxis": {
                    "type": "category",
                    "data": structure,
                    "axisLabel": {
                        "color": "#AAB7C9",
                        "fontSize": 10,
                        "interval": 0,
                        "width": 100,
                        "overflow": "break",
                    },
                    "axisLine": {"lineStyle": {"color": "#35445B"}},
                },
                "yAxis": {
                    "type": "value",
                    "min": 0,
                    "max": 100,
                    "axisLabel": {
                        "color": "#91A0B7",
                        "formatter": "{value}%",
                    },
                    "splitLine": axis_style()["splitLine"],
                },
                "series": [{
                    "type": "bar",
                    "data": [
                        {
                            "value": available[name],
                            "itemStyle": {
                                "color": (
                                    COLORS["cyan"]
                                    if "Equity" in name
                                    else COLORS["amber"]
                                ),
                                "borderRadius": [5, 5, 0, 0],
                            },
                        }
                        for name in structure
                    ],
                    "barWidth": "40%",
                    "label": {
                        "show": True,
                        "position": "top",
                        "color": "#EAF0F8",
                        "formatter": "{c}%",
                    },
                }],
            })

            render_chart(options, 310, f"capital_structure_{year}")
        else:
            chart_empty("No capital structure ratios available.")

    st.caption(
        "Profitability and capital structure use separate scales. "
        "Liabilities to Assets is not plotted on the profitability radar."
    )


# =========================================================
# CHART: PERFORMANCE HEATMAP
# =========================================================

def chart_performance_heatmap(df, growth):
    if growth is None or growth.empty:
        chart_empty("Year-on-year growth data is not available.")
        return

    metrics = [
        metric
        for metric in [
            "Revenue",
            "Net Income",
            "Operating Income",
            "Operating Cash Flow",
            "Cost of Revenue",
        ]
        if metric in growth.columns
    ]

    if not metrics:
        chart_empty()
        return

    years = safe_years(growth)

    valid_years = []
    for year in years:
        try:
            row = growth.loc[int(year)]
            if pd.to_numeric(row, errors="coerce").notna().any():
                valid_years.append(year)
        except (KeyError, TypeError, ValueError):
            continue

    if not valid_years:
        chart_empty("No comparable year-on-year growth observations.")
        return

    heatmap_data = []

    for y_index, metric in enumerate(metrics):
        for x_index, year in enumerate(valid_years):
            value = get_value(growth, int(year), metric)

            if value is None:
                continue

            heatmap_data.append([
                x_index,
                y_index,
                round(value, 2),
            ])

    if not heatmap_data:
        chart_empty()
        return

    values = [point[2] for point in heatmap_data]

    bound = max(
        10,
        min(100, max(abs(value) for value in values)),
    )

    options = chart_base()
    options.update({
        "grid": {
            "left": "22%",
            "right": "7%",
            "top": "10%",
            "bottom": "17%",
            "containLabel": True,
        },
        "tooltip": {
            "position": "top",
            "backgroundColor": "#111A28",
            "borderColor": "#53627A",
            "textStyle": {"color": "#F1F5FC"},
            "formatter": (
                "function(p){"
                "let d=p.value;"
                "return "
                + json.dumps(metrics)
                + "[d[1]]+'<br/>'+"
                + json.dumps(valid_years)
                + "[d[0]]+'<br/>Growth: '+"
                "Number(d[2]).toFixed(2)+'%';"
                "}"
            ),
        },
        "xAxis": {
            "type": "category",
            "data": valid_years,
            "splitArea": {"show": True},
            "axisLabel": {
                "color": "#AAB7C9",
                "fontSize": 11,
            },
            "axisLine": {"lineStyle": {"color": "#35445B"}},
        },
        "yAxis": {
            "type": "category",
            "data": metrics,
            "splitArea": {"show": True},
            "axisLabel": {
                "color": "#AAB7C9",
                "fontSize": 10,
            },
            "axisLine": {"lineStyle": {"color": "#35445B"}},
        },
        "visualMap": {
            "min": -bound,
            "max": bound,
            "calculable": True,
            "orient": "horizontal",
            "left": "center",
            "bottom": 0,
            "textStyle": {"color": "#91A0B7"},
            "inRange": {
                "color": [
                    "#B84E66",
                    "#754A6B",
                    "#263349",
                    "#286F78",
                    "#35D49A",
                ]
            },
        },
        "series": [{
            "type": "heatmap",
            "data": heatmap_data,
            "label": {
                "show": True,
                "color": "#F1F5FC",
                "fontSize": 10,
                "formatter": (
                    "function(p){return Number(p.value[2]).toFixed(1)+'%';}"
                ),
            },
            "emphasis": {
                "itemStyle": {
                    "borderColor": "#FFFFFF",
                    "borderWidth": 1,
                }
            },
            "itemStyle": {
                "borderColor": "#080B12",
                "borderWidth": 3,
                "borderRadius": 3,
            },
        }],
    })

    render_chart(options, 390, "performance_heatmap")

    st.caption(
        "The earliest fiscal year is omitted because it has no previous "
        "year for comparison. Missing and infinite growth observations "
        "are excluded rather than displayed as NaN."
    )


# =========================================================
# CHART: RATIO TRENDS
# =========================================================

def chart_ratio_trends(ratios):
    if ratios is None or ratios.empty:
        chart_empty("No ratio data is available.")
        return

    candidates = [
        metric
        for metric in [
            "Net Profit Margin (%)",
            "Operating Margin (%)",
            "Liabilities to Assets (%)",
            "Equity to Assets (%)",
            "ROE (%)",
            "FCF Margin (%)",
            "CapEx to Revenue (%)",
        ]
        if metric in ratios.columns
    ]

    if not candidates:
        chart_empty()
        return

    selected = st.multiselect(
        "Select ratios to compare",
        candidates,
        default=candidates[:3],
        key="ratio_metric_selector",
    )

    if not selected:
        chart_empty("Select at least one ratio.")
        return

    years = safe_years(ratios)

    series = []

    for index, metric in enumerate(selected):
        values = get_series(ratios, metric)

        series.append({
            "name": metric,
            "type": "line",
            "data": values,
            "smooth": .3,
            "connectNulls": False,
            "symbol": "circle",
            "symbolSize": 8,
            "lineStyle": {
                "color": CHART_COLORS[index % len(CHART_COLORS)],
                "width": 3,
            },
            "itemStyle": {
                "color": CHART_COLORS[index % len(CHART_COLORS)],
            },
            "emphasis": {"focus": "series", "scale": 1.4},
        })

    options = chart_base()
    options.update({
        "legend": {
            "top": 4,
            "textStyle": {"color": "#AAB7C9", "fontSize": 10},
        },
        "grid": {
            "left": "5%",
            "right": "5%",
            "top": "17%",
            "bottom": "10%",
            "containLabel": True,
        },
        "xAxis": {
            "type": "category",
            "data": years,
            "boundaryGap": False,
            "axisLabel": {
                "color": "#AAB7C9",
                "fontSize": 11,
                "interval": 0,
            },
            "axisLine": {"lineStyle": {"color": "#35445B"}},
        },
        "yAxis": {
            "type": "value",
            "axisLabel": {
                "color": "#91A0B7",
                "formatter": "{value}%",
            },
            "splitLine": axis_style()["splitLine"],
        },
        "series": series,
    })

    render_chart(options, 365, "ratio_trends")


# =========================================================
# SIDEBAR AND NAVIGATION
# =========================================================

if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Overview"

if "company_data" not in st.session_state:
    st.session_state["company_data"] = None

if "ticker_loaded" not in st.session_state:
    st.session_state["ticker_loaded"] = None

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []


def sync_sidebar():
    selected = st.session_state["sidebar_navigation"]
    st.session_state["active_page"] = selected
    st.session_state["top_navigation"] = selected


def sync_top():
    selected = st.session_state["top_navigation"]
    st.session_state["active_page"] = selected
    st.session_state["sidebar_navigation"] = selected


with st.sidebar:
    st.markdown(
        """
        <div class="brand">
            <div class="brand-mark">◈</div>
            <div>
                <div class="brand-name">FINSIGHT</div>
                <div class="brand-sub">10K ANALYZER / RESEARCH TERMINAL</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="eyebrow">MARKET INTELLIGENCE</div>',
        unsafe_allow_html=True,
    )

    ticker_input = st.text_input(
        "US-listed company ticker or name",
        value=st.session_state.get("ticker_input", "AAPL"),
        placeholder="Enter ticker or company name, e.g. AAPL or Caterpillar Inc.",
        key="ticker_input",
    )

    load_clicked = st.button(
        "Load company research",
        use_container_width=True,
        key="load_company_button",
    )

    st.divider()

    st.markdown(
        '<div class="eyebrow">RESEARCH TERMINAL</div>',
        unsafe_allow_html=True,
    )

    st.radio(
        "Navigation",
        NAVIGATION,
        index=NAVIGATION.index(
            st.session_state["active_page"]
        ),
        key="sidebar_navigation",
        on_change=sync_sidebar,
        label_visibility="collapsed",
    )

    st.divider()

    st.markdown(
        """
        <div class="muted">
            DATA SOURCES<br>
            <span style="color:#C6D1E0;">SEC EDGAR</span><br>
            SEC Company Facts / Annual Filings<br>
            10-K / 20-F / 40-F<br><br>
            ANALYTICS<br>
            <span style="color:#C6D1E0;">Python / Gemini</span><br>
            Financial calculations<br>
            Filing-grounded AI
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="margin-top:25px;font-family:'DM Mono';font-size:9px;
                    letter-spacing:.12em;color:#64748B;">
            FINSIGHT TERMINAL · BUILD 1.0
        </div>
        """,
        unsafe_allow_html=True,
    )


# =========================================================
# COMPANY LOAD ACTION
# =========================================================

if load_clicked:
    if not ticker_input.strip():
        st.error("Enter a valid US-listed company ticker or name.")
    else:
        try:
            with st.spinner(
                f"Finding the company and retrieving its annual report: {ticker_input.upper()}..."
            ):
                st.session_state["company_data"] = load_company_data(
                    ticker_input
                )
                st.session_state["ticker_loaded"] = ticker_input.upper()
                st.session_state["ai_risk_report"] = None
                st.session_state["chat_history"] = []
                st.session_state["active_page"] = "Overview"

            st.success(
                f"{ticker_input.upper()} research data loaded."
            )
            st.rerun()

        except Exception as error:
            st.error(
                f"Unable to load {ticker_input.upper()}: {error}"
            )


# =========================================================
# TOP BRAND HEADER
# =========================================================

st.markdown(
    """
    <div class="top-terminal-header">
        <div class="top-terminal-header-main">
            <div class="eyebrow">INSTITUTIONAL EQUITY RESEARCH WORKSPACE</div>
            <div style="font-size:12px;line-height:1.5;color:#8C9BB1;">
                SEC filing intelligence · Financial analysis · Risk screening
            </div>
        </div>
        <div class="top-terminal-status"
             style="font-family:'DM Mono';font-size:10px;color:#8C9BB1;
                    border:1px solid #263349;border-radius:8px;padding:8px 11px;">
            LIVE RESEARCH ENVIRONMENT
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# DATA STATE
# =========================================================

data = st.session_state.get("company_data")

if data is None:
    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">FINSIGHT / US EQUITY RESEARCH</div>
            <div class="hero-title">
                Research companies.<br>
                Understand the numbers.
            </div>
            <div class="hero-sub">
                A US SEC filing research workspace for five-year financial
                trends, cash flow intelligence, capital structure analysis
                and filing-grounded AI across selected operating sectors.
            </div>
            <div class="hero-status">
                <span class="status-dot"></span>
                READY FOR COMPANY SEARCH
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            """
            <div class="panel">
                <div class="panel-label">01 / FINANCIAL INTELLIGENCE</div>
                <div class="panel-value">5-Year View</div>
                <div class="panel-note">
                    Revenue, profitability, cash flow, ratios and
                    balance sheet analysis.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col2:
        st.markdown(
            """
            <div class="panel">
                <div class="panel-label">02 / FILING INTELLIGENCE</div>
                <div class="panel-value">10-K Explorer</div>
                <div class="panel-note">
                    Read, search and analyse extracted annual filing
                    sections with export support.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col3:
        st.markdown(
            """
            <div class="panel">
                <div class="panel-label">03 / RESEARCH ASSISTANT</div>
                <div class="panel-value">AI Research</div>
                <div class="panel-note">
                    Filing-grounded risk assessment and contextual
                    financial research.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.info(
        "Enter a ticker in the sidebar and select Load company research "
        "to begin."
    )

    st.stop()


# The display helpers use this source for all subsequent pages and charts.
ACTIVE_SOURCE = str(data.get("source", "SEC")).upper()
if ACTIVE_SOURCE != "SEC":
    ACTIVE_SOURCE = "SEC"
source = ACTIVE_SOURCE


# =========================================================
# ACTIVE COMPANY CONTEXT
# =========================================================

ticker = data["ticker"]
company = data["company"]
report = data["report"]

company_name = (
    company.get("name")
    or ticker
)

financial_df = data["financial_df"]
ratios_df = data["ratios_df"]
enhanced_ratios = data["enhanced_ratios"]
growth_df = calculate_growth_safe(financial_df)
sections = data["sections"]
coverage_df = data["coverage_df"]

latest_year = (
    int(financial_df.index.max())
    if not financial_df.empty
    else None
)

available_years = (
    [int(year) for year in financial_df.index]
    if not financial_df.empty
    else []
)

latest_filing = report.get("latest_filing", {}) if isinstance(report, dict) else {}

if isinstance(latest_filing, str):
    filing_date = latest_filing
else:
    filing_date = (
        latest_filing.get("filingDate")
        or latest_filing.get("filing_date")
        or latest_filing.get("filed")
        or "Not available"
    )

st.markdown(
    f"""
    <div class="hero">
        <div style="display:flex;justify-content:space-between;gap:20px;
                    flex-wrap:wrap;align-items:flex-start;">
            <div style="min-width:0;flex:1;">
                <div class="eyebrow">COMPANY RESEARCH / {html_escape(data.get("source", "SEC"))}</div>
                <div class="hero-title">{html_escape(company_name)}</div>
                <div class="hero-sub">
                    <span class="tag">{html_escape(ticker)}</span>
                    &nbsp; Annual filing intelligence and financial screening
                </div>
                <div class="hero-status">
                    <span class="status-dot"></span>
                    COMPANY DATA LOADED
                </div>
            </div>
            <div style="min-width:170px;text-align:right;">
                <div class="panel-label">LATEST FISCAL YEAR</div>
                <div style="font-size:35px;font-weight:900;color:#F5F7FC;
                            letter-spacing:-.06em;">
                    {latest_year if latest_year else "—"}
                </div>
                <div class="muted">SEC Company Facts</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# =========================================================
# TOP NAVIGATION
# =========================================================

st.radio(
    "Research sections",
    NAVIGATION,
    horizontal=True,
    index=NAVIGATION.index(
        st.session_state["active_page"]
    ),
    key="top_navigation",
    on_change=sync_top,
    label_visibility="collapsed",
)

page = st.session_state["active_page"]

# =========================================================
# PAGE: OVERVIEW
# =========================================================

if page == "Overview":

    section_header(
        "Executive Overview",
        "Five-year financial position and latest reported performance.",
    )

    if latest_year is not None:
        selected_year = st.select_slider(
            "Fiscal year",
            options=available_years,
            value=latest_year,
            format_func=lambda year: str(year),
            key="overview_year_selector",
        )
    else:
        selected_year = None

    if selected_year is not None:
        revenue = get_value(financial_df, selected_year, "Revenue")
        net_income = get_value(financial_df, selected_year, "Net Income")
        operating_income = get_value(
            financial_df, selected_year, "Operating Income"
        )
        fcf = get_value(
            enhanced_ratios, selected_year, "FCF"
        )

        revenue_growth = get_value(growth_df, selected_year, "Revenue")
        net_income_growth = get_value(
            growth_df, selected_year, "Net Income"
        )

        k1, k2, k3, k4 = st.columns(4)

        k1.metric(
            "Revenue",
            money(revenue),
            pct(revenue_growth) if revenue_growth is not None else None,
        )

        k2.metric(
            "Net Income",
            money(net_income),
            pct(net_income_growth) if net_income_growth is not None else None,
        )

        k3.metric(
            "Operating Income",
            money(operating_income),
        )

        k4.metric(
            "Simplified Free Cash Flow",
            money(fcf),
        )

    section_header(
        "Financial Performance",
        "Interactive five-year trends. Hover for exact reported values.",
    )

    chart_financial_trends(financial_df)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Revenue and revenue growth**")
        chart_revenue_growth(financial_df, growth_df)

    with col2:
        st.markdown("**Operating cash flow vs. net income**")

        if (
            "Operating Cash Flow" in financial_df.columns
            and "Net Income" in financial_df.columns
        ):
            years = safe_years(financial_df)

            series = [
                make_line_series(
                    "Operating Cash Flow",
                    get_series(financial_df, "Operating Cash Flow"),
                    COLORS["cyan"],
                ),
                make_line_series(
                    "Net Income",
                    get_series(financial_df, "Net Income"),
                    COLORS["violet"],
                ),
            ]

            options = chart_base()
            options.update({
                "legend": {
                    "top": 4,
                    "textStyle": {"color": "#AAB7C9"},
                },
                "xAxis": {
                    "type": "category",
                    "data": years,
                    **axis_style(),
                },
                "yAxis": {
                    "type": "value",
                    "axisLabel": {
                        "color": "#91A0B7",
                        "formatter": chart_axis_formatter(),
                    },
                    "splitLine": axis_style()["splitLine"],
                },
                "series": series,
            })

            render_chart(options, 350, "ocf_vs_net_income")
        else:
            chart_empty()

    section_header(
        "Latest Financial Position",
        "Key balance sheet and cash flow indicators.",
    )

    if selected_year is not None:
        assets = get_value(financial_df, selected_year, "Total Assets")
        liabilities = get_value(
            financial_df, selected_year, "Total Liabilities"
        )
        equity = get_value(
            financial_df, selected_year, "Shareholders Equity"
        )
        cash = get_value(
            financial_df, selected_year, "Cash and Cash Equivalents"
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric("Total Assets", money(assets))
        c2.metric("Total Liabilities", money(liabilities))
        c3.metric("Shareholders Equity", money(equity))
        c4.metric("Cash and Cash Equivalents", money(cash))

        st.caption(
            f"Financial amounts are displayed in {data['currency']} "
            f"({data['reporting_unit']}). Values are extracted from the "
            "SEC Company Facts API "
            "and may not include every company-specific reporting adjustment."
        )


# =========================================================
# PAGE: FINANCIAL LAB
# =========================================================

elif page == "Financial Lab":

    section_header(
        "Financial Lab",
        "Cash generation, earnings conversion and capital structure.",
    )

    if latest_year is None:
        chart_empty("No financial years were extracted.")
        st.stop()

    selected_year = st.select_slider(
        "Analysis year",
        options=available_years,
        value=latest_year,
        format_func=lambda year: str(year),
        key="financial_lab_year",
    )

    st.markdown(
        f"""
        <div style="display:flex;justify-content:space-between;
                    align-items:center;flex-wrap:wrap;gap:10px;margin:12px 0 18px;">
            <div style="font-size:19px;font-weight:800;color:#F1F5FC;">
                Financial analysis · {selected_year}
            </div>
            <span class="tag">{html_escape(data["currency"])} / {html_escape(data["reporting_unit"].upper())}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    ocf = get_value(financial_df, selected_year, "Operating Cash Flow")
    capex_raw = get_value(
        financial_df, selected_year, "Capital Expenditure"
    )
    fcf = (
        ocf - abs(capex_raw)
        if ocf is not None and capex_raw is not None
        else None
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Operating Cash Flow", money(ocf))
    col2.metric(
        "Capital Expenditure",
        money(abs(capex_raw)) if capex_raw is not None else "—",
    )
    col3.metric("Simplified FCF", money(fcf))

    render_balance_sheet_check(financial_df, selected_year)
    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("### Cash Flow Waterfall")
        chart_cashflow_waterfall(financial_df, selected_year)

    with right:
        st.markdown("### Revenue-to-Net-Income Bridge")
        chart_revenue_bridge(financial_df, selected_year)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.markdown("### Balance Sheet Treemap")
        chart_balance_sheet(financial_df, selected_year)

    with right:
        st.markdown("### Cash Flow Allocation")
        chart_cashflow_sankey(financial_df, selected_year)

    st.divider()

    st.markdown("### Financial Health Profile")
    chart_health_radar(
        financial_df,
        enhanced_ratios,
        selected_year,
    )

    st.markdown("### Financial Reconciliation Notes")

    with st.expander("Free cash flow formula and limitations"):
        st.markdown(
            """
            **Simplified Free Cash Flow = Operating Cash Flow − Capital Expenditure**

            - Operating Cash Flow is taken from the selected company financial data source.
            - Capital Expenditure is the absolute value of the extracted
              property, plant and equipment acquisition figure.
            - CapEx is treated as a deduction even if the source record
              is already presented as a negative cash flow.
            - This is a simplified analytical calculation, not a substitute
              for a company's own non-GAAP free cash flow definition.
            """
        )

    with st.expander("Revenue-to-Net-Income bridge methodology"):
        st.markdown(
            """
            The bridge displays available reported line items:

            1. Revenue.
            2. Cost of Revenue.
            3. Simplified Gross Profit = Revenue − Cost of Revenue.
            4. Operating Income.
            5. Net Income.

            R&D, SG&A, depreciation and amortisation, interest and tax are
            not separately estimated or invented. Operating expenses and
            below-operating items are shown as derived residuals only.
            """
        )
# =========================================================
# PAGE: PERFORMANCE
# =========================================================

elif page == "Performance":

    section_header(
        "Performance Intelligence",
        "Growth, profitability, capital efficiency and screening metrics.",
    )

    if financial_df.empty:
        chart_empty()
        st.stop()

    latest_year = int(financial_df.index.max())

    st.markdown("### Performance Heatmap")
    chart_performance_heatmap(financial_df, growth_df)

    st.divider()

    st.markdown("### Ratio Trends")
    chart_ratio_trends(enhanced_ratios)

    st.divider()

    st.markdown("### Screening Metrics")

    screening_metrics = [
        "Net Profit Margin (%)",
        "Operating Margin (%)",
        "ROE (%)",
        "Liabilities to Assets (%)",
        "Equity to Assets (%)",
        "CapEx to Revenue (%)",
        "FCF Margin (%)",
        "FCF Conversion (%)",
        "OCF to Net Income (x)",
        "Cash / Total Liabilities (%)",
    ]

    available_screening = [
        metric
        for metric in screening_metrics
        if metric in enhanced_ratios.columns
    ]

    if available_screening:
        latest_ratios = enhanced_ratios.loc[latest_year]
        cols = st.columns(3)

        for index, metric in enumerate(available_screening):
            value = safe_float(latest_ratios.get(metric))

            if value is None:
                display_value = "—"
            elif "(%)" in metric:
                display_value = pct(value)
            else:
                display_value = ratio(value)

            with cols[index % 3]:
                st.metric(metric, display_value)
    else:
        chart_empty("No additional screening ratios could be calculated.")

    st.divider()

    st.markdown("### Year-on-Year Growth")

    if growth_df is not None and not growth_df.empty:
        display_growth = growth_df.iloc[1:].copy()

        display_growth.index = [
            str(int(year))
            for year in display_growth.index
        ]

        display_growth = display_growth.apply(
            pd.to_numeric,
            errors="coerce",
        )

        display_growth = display_growth.replace(
            [np.inf, -np.inf],
            np.nan,
        )

        display_growth = display_growth.round(2).fillna("—")

        st.dataframe(
            display_growth,
            use_container_width=True,
            height=260,
        )

        st.caption(
            "The earliest year is omitted because no preceding fiscal "
            "year is available for comparison. Missing observations "
            "are displayed as em dashes."
        )
    else:
        chart_empty("Growth data is not available.")

    st.divider()

    st.markdown("### Reported Financial Data")

    financial_display = format_financial_table(
        financial_df,
        billions=True,
    )

    st.dataframe(
        financial_display,
        use_container_width=True,
        height=340,
    )

    st.caption(
        f"Financial data is displayed in {chart_unit_name()}, except EPS "
        f"which is shown per share in {data['currency']}. "
        "This table presents extracted values, not analyst estimates."
    )


# =========================================================
# PAGE: 10-K EXPLORER
# =========================================================

elif page == "10-K Explorer":

    section_header(
        "Annual Filing Explorer",
        "Search, read, analyse and export extracted filing sections.",
    )

    st.markdown(
        f"""
        <div class="panel">
            <div class="panel-label">LATEST ANNUAL FILING</div>
            <div class="panel-value">{html_escape(company_name)}</div>
            <div class="panel-note">
                Ticker: {html_escape(ticker)}
                &nbsp; · &nbsp; Filing date: {html_escape(filing_date)}
                &nbsp; · &nbsp; Extracted words:
                {data["statistics"].get("word_count", 0):,}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not sections:
        st.warning(
            "The filing text was retrieved, but no structured filing sections "
            "were detected. The complete extracted text remains available below."
        )

    section_names = list(sections.keys())

    if section_names:
        default_section = (
            "Item 1A: Risk Factors"
            if "Item 1A: Risk Factors" in section_names
            else section_names[0]
        )

        selected_section = st.selectbox(
            "Navigate to filing section",
            section_names,
            index=section_names.index(default_section),
            key="filing_section_selector",
        )

        search_term = st.text_input(
            "Search within this section",
            placeholder="Search terms, disclosures, figures or keywords...",
            key="section_search_term",
        )

        section_text = sections.get(selected_section, "")
        cleaned_section = clean_section_text(section_text)

        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;
                        align-items:center;gap:10px;flex-wrap:wrap;
                        margin:14px 0;">
                <div style="font-size:20px;font-weight:800;color:#F1F5FC;">
                    {html_escape(selected_section)}
                </div>
                <span class="tag">
                    {len(cleaned_section.split()):,} WORDS
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if search_term:
            matches = len(
                re.findall(
                    re.escape(search_term),
                    cleaned_section,
                    flags=re.IGNORECASE,
                )
            )

            st.caption(f"{matches:,} matching occurrence(s) found.")

        st.markdown(
            section_to_html(cleaned_section, search_term),
            unsafe_allow_html=True,
        )

        with st.expander("View raw extracted text"):
            st.text_area(
                "Raw section text",
                value=section_text,
                height=280,
                key=make_key("raw_section", selected_section),
            )

        pdf_bytes = create_pdf(
            f"{company_name} | {selected_section}",
            cleaned_section,
        )

        col1, col2 = st.columns(2)

        with col1:
            st.download_button(
                "Download section PDF",
                data=pdf_bytes,
                file_name=(
                    f"{ticker}_{selected_section.replace(' ', '_')}.pdf"
                ),
                mime="application/pdf",
                use_container_width=True,
                key="download_section_pdf",
            )

        with col2:
            st.download_button(
                "Download section TXT",
                data=cleaned_section.encode("utf-8"),
                file_name=(
                    f"{ticker}_{selected_section.replace(' ', '_')}.txt"
                ),
                mime="text/plain",
                use_container_width=True,
                key="download_section_txt",
            )

        st.divider()

        st.markdown("### Section Intelligence")

        if st.button(
            "Generate section analysis",
            key="generate_section_analysis",
            use_container_width=True,
        ):
            try:
                with st.spinner("Analysing filing section with Gemini..."):
                    summary = call_ai_function(
                        summarize_filing_section,
                        {
                            "section_name": selected_section,
                            "section_text": cleaned_section,
                            "company_name": company_name,
                            "filing_text": data["clean_text"],
                            "sections": sections,
                        },
                    )

                st.session_state["section_summary"] = summary
                st.session_state["section_summary_name"] = selected_section

            except Exception as error:
                st.error(f"Section analysis failed: {error}")

        if (
            st.session_state.get("section_summary")
            and st.session_state.get("section_summary_name") == selected_section
        ):
            st.markdown(st.session_state["section_summary"])

    else:
        st.warning("No structured filing sections are available.")

    with st.expander("Full extracted filing text"):
        full_text = clean_section_text(data["clean_text"])

        full_search = st.text_input(
            "Search complete filing",
            placeholder="Search the full extracted filing...",
            key="full_filing_search",
        )

        if full_search:
            occurrences = len(
                re.findall(
                    re.escape(full_search),
                    full_text,
                    flags=re.IGNORECASE,
                )
            )
            st.caption(
                f"{occurrences:,} matching occurrence(s) found. "
                "Use the section selector above for focused reading."
            )

        st.text_area(
            "Full extracted filing",
            value=full_text,
            height=350,
            key="full_filing_reader",
        )

        st.download_button(
            "Download complete filing PDF",
            data=create_pdf(
                f"{company_name} | Complete Annual Report Extract",
                full_text,
            ),
            file_name=f"{ticker}_complete_annual_report_extract.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="download_complete_filing",
        )


# =========================================================
# PAGE: RISK INTELLIGENCE
# =========================================================

elif page == "Risk Intelligence":

    section_header(
        "Risk Intelligence",
        "Filing-grounded risk assessment and investor-oriented interpretation.",
    )

    risk_section = "Item 1A: Risk Factors"
    risk_options = list(sections.keys())

    if "Item 1A: Risk Factors" not in sections:
        st.warning(
            "Item 1A: Risk Factors was not detected as a separate section. "
            "The extracted filing may still contain the disclosure within another section. "
            "Verify the source text before relying on the risk analysis."
        )

    if risk_options:
        risk_index = (
            risk_options.index(risk_section)
            if risk_section in risk_options
            else 0
        )

        selected_risk_section = st.selectbox(
            "Risk disclosure section",
            risk_options,
            index=risk_index,
            key="risk_section_selector",
        )
    else:
        selected_risk_section = None
        st.warning(
            "Item 1A: Risk Factors was not detected. AI can still review "
            "the available filing context."
        )

    st.markdown(
        """
        <div class="panel">
            <div class="panel-label">RESEARCH METHODOLOGY</div>
            <div style="font-size:15px;font-weight:700;color:#EAF0F8;margin-top:8px;">
                Filing evidence → Exposure assessment → Investor relevance
            </div>
            <div class="panel-note">
                Risk conclusions are generated from the supplied filing context.
                They are analytical interpretations, not official company ratings.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button(
        "Generate filing risk assessment",
        use_container_width=True,
        key="generate_risk_assessment",
    ):
        try:
            with st.spinner(
                "Reviewing filing disclosures and financial trends..."
            ):
                risk_report = call_ai_function(
                    analyze_filing,
                    {
                        "filing_text": data["clean_text"]
                        + ai_currency_instruction(),
                        "sections": sections,
                        "company_name": company_name,
                        "financial_df": financial_df,
                        "ratios_df": enhanced_ratios,
                        "selected_section": selected_risk_section,
                    },
                )

            st.session_state["ai_risk_report"] = risk_report

        except Exception as error:
            st.error(f"Risk assessment failed: {error}")

    risk_report = st.session_state.get("ai_risk_report")

    if risk_report:
        st.divider()
        st.markdown("### Research Risk Assessment")
        st.markdown(risk_report)

        st.download_button(
            "Download risk assessment",
            data=create_pdf(
                f"{company_name} | Risk Assessment",
                str(risk_report),
            ),
            file_name=f"{ticker}_risk_assessment.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="download_risk_report",
        )

    if selected_risk_section:
        with st.expander("Read source risk disclosure"):
            st.markdown(
                section_to_html(
                    clean_section_text(sections[selected_risk_section])
                ),
                unsafe_allow_html=True,
            )

    st.divider()

    st.markdown("### Risk Research Checklist")

    risk_checklist = [
        "Business model and competitive exposure",
        "Market and customer concentration",
        "Regulatory and legal exposure",
        "Cybersecurity and operational resilience",
        "Liquidity and financing risks",
        "Management discussion and forward-looking uncertainties",
    ]

    for item in risk_checklist:
        st.markdown(
            f"""
            <div class="risk-card">
                <span style="color:#A78BFA;font-weight:800;">◈</span>
                &nbsp; {html_escape(item)}
            </div>
            """,
            unsafe_allow_html=True,
        )


# =========================================================
# PAGE: ASK FINSIGHT
# =========================================================

elif page == "Ask FINSIGHT":

    section_header(
        "Ask FINSIGHT",
        "A filing-grounded research assistant for company-specific questions.",
    )

    st.markdown(
        """
        <div class="panel">
            <div class="panel-label">RESEARCH ASSISTANT</div>
            <div style="font-size:19px;font-weight:800;color:#F1F5FC;margin-top:8px;">
                Ask questions. Follow the evidence.
            </div>
            <div class="panel-note">
                Responses use the extracted annual filing and company
                financial data supplied to the model. Missing information
                should be identified rather than invented.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for message in st.session_state["chat_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input(
        f"Ask about {company_name}, its financials or filing disclosures..."
    )

    if question:
        st.session_state["chat_history"].append({
            "role": "user",
            "content": question,
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Reviewing company evidence..."):
                try:
                    answer = call_ai_function(
                        ask_filing_question,
                        {
                            "question": question + ai_currency_instruction(),
                            "filing_text": data["clean_text"],
                            "sections": sections,
                            "company_name": company_name,
                            "financial_df": financial_df,
                            "ratios_df": enhanced_ratios,
                            "chat_history": st.session_state["chat_history"][:-1],
                        },
                    )

                    st.markdown(answer)

                    st.session_state["chat_history"].append({
                        "role": "assistant",
                        "content": str(answer),
                    })

                    st.session_state["last_ai_question"] = question
                    st.session_state["last_ai_answer"] = str(answer)

                except Exception as error:
                    st.error(f"Unable to generate a response: {error}")

    if st.session_state.get("last_ai_answer"):
        st.divider()

        if st.button(
            "Generate suggested follow-up questions",
            key="generate_followups",
        ):
            try:
                with st.spinner("Generating relevant research questions..."):
                    followups = call_ai_function(
                        generate_follow_up_questions,
                        {
                            "question": st.session_state.get(
                                "last_ai_question", ""
                            ),
                            "answer": st.session_state.get(
                                "last_ai_answer", ""
                            ),
                            "company_name": company_name,
                            "chat_history": st.session_state["chat_history"],
                            "sections": sections,
                        },
                    )

                if isinstance(followups, str):
                    try:
                        followups = json.loads(followups)
                    except json.JSONDecodeError:
                        followups = [followups]

                if isinstance(followups, dict):
                    followups = (
                        followups.get("questions")
                        or followups.get("followups")
                        or list(followups.values())
                    )

                st.session_state["followup_questions"] = [
                    str(item)
                    for item in followups
                    if item
                ][:5]

            except Exception as error:
                st.error(f"Could not generate follow-ups: {error}")

        followups = st.session_state.get("followup_questions", [])

        if followups:
            st.markdown("### Suggested research questions")

            for index, followup in enumerate(followups):
                if st.button(
                    followup,
                    key=f"followup_{index}",
                    use_container_width=True,
                ):
                    st.session_state["pending_followup"] = followup
                    st.rerun()

    pending = st.session_state.pop("pending_followup", None)

    if pending:
        st.session_state["chat_history"].append({
            "role": "user",
            "content": pending,
        })

        try:
            answer = call_ai_function(
                ask_filing_question,
                {
                    "question": pending + ai_currency_instruction(),
                    "filing_text": data["clean_text"],
                    "sections": sections,
                    "company_name": company_name,
                    "financial_df": financial_df,
                    "ratios_df": enhanced_ratios,
                    "chat_history": st.session_state["chat_history"][:-1],
                },
            )

            st.session_state["chat_history"].append({
                "role": "assistant",
                "content": str(answer),
            })

            st.session_state["last_ai_question"] = pending
            st.session_state["last_ai_answer"] = str(answer)

        except Exception as error:
            st.error(f"Follow-up analysis failed: {error}")

        st.rerun()

    if st.session_state["chat_history"]:
        if st.button(
            "Clear research conversation",
            key="clear_chat",
        ):
            st.session_state["chat_history"] = []
            st.session_state["followup_questions"] = []
            st.session_state["last_ai_answer"] = None
            st.session_state["last_ai_question"] = None
            st.rerun()


# =========================================================
# PAGE: DATA QUALITY
# =========================================================

elif page == "Data Quality":

    section_header(
        "Data Quality & Source Audit",
        "Extraction coverage, source transparency and calculation controls.",
    )

    st.markdown("### Data Extraction Coverage")

    st.write(
        "Financial metrics retrieved from "
        + "the SEC Company Facts API."
    )

    st.dataframe(
        coverage_df,
        use_container_width=True,
        height=420,
    )
    st.caption(
        "Where a standard SEC fact is unavailable, selected values may be derived "
        "from other reported facts (for example, liabilities = assets − equity). "
        "Check the methodology and source filing before using derived values."
    )

    if (
        coverage_df is not None
        and not coverage_df.empty
        and "status" in coverage_df.columns
    ):
        found_count = (
            coverage_df["status"] == "FOUND"
        ).sum()

        total_count = len(coverage_df)

        st.metric(
            "Metrics successfully extracted",
            f"{found_count}/{total_count}",
        )

    st.divider()

    st.markdown("### Filing Extraction Coverage")

    important_sections = [
        "Item 1: Business",
        "Item 1A: Risk Factors",
        "Item 7: Management Discussion and Analysis",
        "Item 8: Financial Statements",
    ]

    for section in important_sections:
        if section in sections:
            st.success(f"{section} extracted")
        else:
            st.warning(f"{section} not detected")

    st.divider()

    st.markdown("### Filing Statistics")

    statistics = data["statistics"]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Words extracted",
        f'{statistics.get("word_count", 0):,}',
    )

    c2.metric(
        "Characters extracted",
        f'{statistics.get("character_count", 0):,}',
    )

    c3.metric(
        "Sections detected",
        f"{len(sections):,}",
    )

    st.divider()

    st.markdown("### Source Information")

    st.write("**Financial figures:** " + "SEC EDGAR Company Facts API.")
    st.write("**Annual filing:** " + "SEC EDGAR annual filing.")
    st.write("**Financial calculations:** Python and pandas.")
    st.write("**Interactive visualisations:** Apache ECharts.")
    st.write("**Narrative interpretation:** Gemini AI.")

    st.caption(
        "AI interpretations should be checked against the original filing. "
        "Extracted financial figures and AI interpretations are separate outputs."
    )

    st.divider()

    st.markdown("### Analytical Methodology")

    st.markdown(
        """
        **Data and calculation limitations**

        1. SEC XBRL facts may differ in company-specific tagging,
           presentation and reporting classifications. Filing extraction can
           omit, duplicate or misclassify section content.
        2. SEC annual facts are grouped using reporting period end dates and annual filing records.
        3. Ratios are calculated only when the underlying inputs exist.
        4. Simplified FCF is Operating Cash Flow minus the absolute value
           of extracted Capital Expenditure.
        5. The revenue-to-net-income bridge displays extracted reported
           line items and does not invent unreported expense components.
        6. US issuer financial values are shown in USD billions. EPS is shown
           in USD per share. Foreign-currency disclosures must be interpreted
           in their original context.
        """
    )


# =========================================================
# GLOBAL ANALYTICAL DISCLAIMER
# =========================================================

st.markdown(
    """
    <div class="footer">
        <div>
            FINSIGHT · US EQUITY RESEARCH TERMINAL
        </div>
        <div>
            SEC XBRL coverage and annual-report text extraction can omit,
            duplicate, or classify company-specific line items differently.
            FCF and bridge values are simplified analytical calculations,
            not reported financial-statement subtotals; verify against filings.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)