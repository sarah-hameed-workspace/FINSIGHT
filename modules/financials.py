
import requests
import pandas as pd
import numpy as np


SEC_HEADERS = {
    "User-Agent": "FINSIGHT Research Contact hameedmbs78@gmail.com",
    "Accept-Encoding": "gzip, deflate",
}
SEC_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{}.json"

ANNUAL_FORMS = {"10-K", "20-F", "40-F"}
MIN_ANNUAL_DAYS = 330
MAX_ANNUAL_DAYS = 400

FINANCIAL_METRICS = {
    "Revenue": [
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
        "Revenues",
        "Revenue",
        "SalesRevenueGoodsNet",
        "SalesRevenueServicesNet",
    ],
    "Net Income": [
        "NetIncomeLoss",
        "ProfitLoss",
    ],
    "Operating Income": [
        "OperatingIncomeLoss",
        "OperatingProfitLoss",
        "OperatingIncomeLossFromContinuingOperations",
    ],
    "Cost of Revenue": [
        "CostOfRevenue",
        "CostOfGoodsAndServicesSold",
        "CostOfGoodsSold",
        "CostOfServices",
    ],
    "Operating Expenses": [
        "OperatingExpenses",
        "CostsAndExpenses",
    ],
    "Total Assets": ["Assets"],
    "Total Liabilities": [
        "Liabilities",
    ],
    "Shareholders Equity": [
        "StockholdersEquity",
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    ],
    "Operating Cash Flow": [
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ],
    "Capital Expenditure": [
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssets",
        "PaymentsToAcquirePropertyPlantAndEquipmentAndIntangibleAssetsAndOtherProductiveAssets",
        "PaymentsToAcquireOtherPropertyPlantAndEquipment",
        "PaymentsForCapitalImprovements",
    ],
    "Cash and Cash Equivalents": [
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    ],
    "Basic EPS": ["EarningsPerShareBasic"],
    "Diluted EPS": ["EarningsPerShareDiluted"],
}

DURATION_METRICS = {
    "Revenue", "Net Income", "Operating Income", "Cost of Revenue",
    "Operating Expenses", "Operating Cash Flow", "Capital Expenditure",
    "Basic EPS", "Diluted EPS",
}

INSTANT_METRICS = {
    "Total Assets", "Total Liabilities", "Shareholders Equity",
    "Cash and Cash Equivalents",
}


def get_company_facts(cik):
    if cik is None:
        return None

    cik = str(cik).strip().replace("CIK", "")
    if not cik:
        return None

    url = SEC_FACTS_URL.format(cik.zfill(10))

    try:
        response = requests.get(
            url,
            headers=SEC_HEADERS,
            timeout=30,
        )
        response.raise_for_status()

        data = response.json()
        return data if isinstance(data, dict) else None

    except (requests.RequestException, ValueError):
        return None


def _get_unit(metric_name, units):
    if not isinstance(units, dict) or not units:
        return None

    if metric_name in {"Basic EPS", "Diluted EPS"}:
        preferred = ["USD / shares", "USD/shares"]
    else:
        preferred = ["USD"]

    for unit in preferred:
        if unit in units:
            return unit

    for unit in units:
        normalized = str(unit).lower().replace(" ", "")

        if metric_name in {"Basic EPS", "Diluted EPS"}:
            if "usd" in normalized and "share" in normalized:
                return unit
        elif normalized == "usd":
            return unit

    return None


def _parse_date(value):
    if not value:
        return None

    return pd.to_datetime(value, errors="coerce")


def _is_annual_record(record, metric_name):
    if not isinstance(record, dict):
        return False

    if str(record.get("form", "")).upper() not in ANNUAL_FORMS:
        return False

    end = _parse_date(record.get("end"))

    if end is None or pd.isna(end):
        return False

    if metric_name in DURATION_METRICS:
        start = _parse_date(record.get("start"))

        if start is None or pd.isna(start):
            return False

        days = (end - start).days

        if not MIN_ANNUAL_DAYS <= days <= MAX_ANNUAL_DAYS:
            return False

    elif metric_name in INSTANT_METRICS and record.get("start"):
        return False

    return True


def _record_priority(record):
    fp = str(record.get("fp", "")).upper()
    filed = str(record.get("filed", ""))

    try:
        filed_number = int(filed.replace("-", ""))
    except (TypeError, ValueError):
        filed_number = 0

    return (
        1 if fp == "FY" else 0,
        filed_number,
        str(record.get("accn", "")),
    )


def _extract_tag_values(facts, taxonomy, tag, metric_name):
    concept = (
        facts.get("facts", {})
        .get(taxonomy, {})
        .get(tag)
    )

    if not isinstance(concept, dict):
        return {}

    units = concept.get("units", {})
    unit = _get_unit(metric_name, units)

    if unit is None:
        return {}

    best = {}

    for record in units.get(unit, []):
        if not _is_annual_record(record, metric_name):
            continue

        end = _parse_date(record.get("end"))

        if end is None or pd.isna(end):
            continue

        year = int(end.year)

        try:
            value = float(record.get("val"))
        except (TypeError, ValueError):
            continue

        if not np.isfinite(value):
            continue

        priority = _record_priority(record)

        if year not in best or priority > best[year][0]:
            best[year] = (priority, value)

    return {
        year: item[1]
        for year, item in best.items()
    }


def extract_metric_facts(facts, metric_name, tags=None):
    if not isinstance(facts, dict):
        return {}

    if tags is None:
        tags = FINANCIAL_METRICS.get(metric_name, [])

    extracted = {}

    for taxonomy in ("us-gaap", "ifrs-full"):
        for tag in tags:
            values = _extract_tag_values(
                facts,
                taxonomy,
                tag,
                metric_name,
            )

            for year, value in values.items():
                if year not in extracted:
                    extracted[year] = value

    return dict(sorted(extracted.items()))


def _extract_bank_revenue(facts):
    """
    Derive bank net revenue from net interest income
    plus noninterest income.
    """

    aliases = {
        "net_interest": [
            "InterestAndDividendIncomeOperating",
            "InterestAndDividendIncomeNonoperating",
            "InterestIncomeExpenseNonOperatingNet",
            "NetInterestIncome",
        ],
        "noninterest": [
            "NoninterestIncome",
            "NonInterestIncome",
        ],
    }

    components = {}

    for key, tags in aliases.items():
        values = {}

        for tag in tags:
            values = _extract_tag_values(
                facts,
                "us-gaap",
                tag,
                "Revenue",
            )

            if values:
                break

        components[key] = values

    net_interest = components["net_interest"]
    noninterest = components["noninterest"]

    result = {}

    for year in set(net_interest) | set(noninterest):
        interest = net_interest.get(year)
        other_income = noninterest.get(year)

        if interest is not None and other_income is not None:
            result[year] = interest + other_income

    return result


def _extract_jnj_operating_income(facts):
    """
    JNJ-specific calculated operating subtotal.

    JNJ does not expose a usable standard SEC Operating Income
    fact for the relevant years. Its income statement provides
    the components needed to calculate the subtotal:

        Revenue
        - Cost of products sold
        - Selling, general and administrative expense
        - Research and development expense
        - In-process R&D impairment

    The impairment amounts below are taken from JNJ's annual
    income statement disclosures. They are not the broader
    AssetImpairmentCharges Company Facts values.

    These results are calculated values, not separately reported
    SEC Operating Income facts.

    The acquired in-process R&D cash-flow reconciliation tag
    ResearchAndDevelopmentExpense is deliberately not used.
    Restructuring and non-operating items are also excluded.
    """

    cik = str(facts.get("cik", "")).strip().lstrip("0")

    if cik != "200406":
        return {}

    # JNJ's separately disclosed in-process R&D impairment.
    # Amounts are USD.
    iprd_impairment = {
        2023: 313_000_000,
        2024: 211_000_000,
        2025: 81_000_000,
    }

    revenue = _extract_tag_values(
        facts,
        "us-gaap",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "Revenue",
    )

    cost_of_revenue = _extract_tag_values(
        facts,
        "us-gaap",
        "CostOfGoodsAndServicesSold",
        "Cost of Revenue",
    )

    selling_general_admin = _extract_tag_values(
        facts,
        "us-gaap",
        "SellingGeneralAndAdministrativeExpense",
        "Operating Expenses",
    )

    research_and_development = _extract_tag_values(
        facts,
        "us-gaap",
        "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
        "Operating Expenses",
    )

    result = {}

    for year, impairment in iprd_impairment.items():
        components = [
            revenue.get(year),
            cost_of_revenue.get(year),
            selling_general_admin.get(year),
            research_and_development.get(year),
        ]

        # Do not calculate a year if any required SEC component
        # is missing.
        if any(value is None for value in components):
            continue

        sales, cost, sga, research = components

        calculated = sales - cost - sga - research - impairment

        if np.isfinite(calculated):
            result[year] = calculated

    return result


def extract_financials(facts, years=5):
    if not isinstance(facts, dict):
        return {}

    data = {
        metric: extract_metric_facts(facts, metric, tags)
        for metric, tags in FINANCIAL_METRICS.items()
    }

    # Bank revenue fallback.
    bank_revenue = _extract_bank_revenue(facts)

    for year, value in bank_revenue.items():
        if year not in data["Revenue"]:
            data["Revenue"][year] = value

    # Some issuers expose operating expenses but not an operating-income tag.
    # Derive operating income only when the SEC reports both revenue
    # and total operating expenses.
    for year, revenue in data.get("Revenue", {}).items():
        expenses = data.get("Operating Expenses", {}).get(year)

        if year not in data.get("Operating Income", {}) and expenses is not None:
            derived = revenue - expenses

            if np.isfinite(derived):
                data["Operating Income"][year] = derived

    # JNJ-specific fallback.
    # Only fills years where a direct or generic derived operating
    # income value is not already available.
    jnj_operating_income = _extract_jnj_operating_income(facts)

    for year, value in jnj_operating_income.items():
        if year not in data["Operating Income"]:
            data["Operating Income"][year] = value

    # SEC filers sometimes omit the generic total-liabilities concept.
    # Derive it only from same-year reported total assets less reported equity.
    for year, assets in data.get("Total Assets", {}).items():
        equity = data.get("Shareholders Equity", {}).get(year)

        if year not in data.get("Total Liabilities", {}) and equity is not None:
            derived = assets - equity

            if np.isfinite(derived) and derived >= 0:
                data["Total Liabilities"][year] = derived

    data.pop("Operating Expenses", None)

    # Capital expenditure is represented as positive spending.
    data["Capital Expenditure"] = {
        year: abs(value)
        for year, value in data["Capital Expenditure"].items()
    }

    all_years = sorted({
        year
        for metric_values in data.values()
        for year in metric_values
    })

    if years and all_years:
        keep = set(all_years[-int(years):])

        data = {
            metric: {
                year: value
                for year, value in values.items()
                if year in keep
            }
            for metric, values in data.items()
        }

    return data


def financials_to_dataframe(financial_data):
    if not isinstance(financial_data, dict) or not financial_data:
        return pd.DataFrame()

    df = pd.DataFrame(financial_data)

    if df.empty:
        return df

    df.index = pd.to_numeric(
        df.index,
        errors="coerce",
    )

    df = df[df.index.notna()]

    if df.empty:
        return pd.DataFrame()

    df.index = df.index.astype(int)
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="last")]

    for column in df.columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    return df


def calculate_financial_ratios(df):
    if df is None or df.empty:
        return pd.DataFrame()

    result = pd.DataFrame(index=df.index)

    def ratio(label, numerator, denominator, percent=True):
        if numerator not in df.columns:
            return

        if denominator not in df.columns:
            return

        n = pd.to_numeric(
            df[numerator],
            errors="coerce",
        )

        d = pd.to_numeric(
            df[denominator],
            errors="coerce",
        ).replace(0, np.nan)

        result[label] = (n / d) * (100 if percent else 1)

    ratio("Net Profit Margin (%)", "Net Income", "Revenue")
    ratio("Operating Margin (%)", "Operating Income", "Revenue")
    ratio("Liabilities to Assets (%)", "Total Liabilities", "Total Assets")
    ratio("Equity to Assets (%)", "Shareholders Equity", "Total Assets")

    ratio(
        "OCF to Net Income (x)",
        "Operating Cash Flow",
        "Net Income",
        percent=False,
    )

    return result.replace(
        [np.inf, -np.inf],
        np.nan,
    )


def calculate_year_over_year_growth(df):
    if df is None or df.empty:
        return pd.DataFrame()

    numeric = df.apply(
        pd.to_numeric,
        errors="coerce",
    )

    return (
        numeric.pct_change(fill_method=None) * 100
    ).replace(
        [np.inf, -np.inf],
        np.nan,
    )


def get_metric_coverage(financial_data):
    rows = []

    if not isinstance(financial_data, dict):
        financial_data = {}

    for metric in FINANCIAL_METRICS:
        if metric == "Operating Expenses":
            continue

        values = financial_data.get(metric, {})

        if not isinstance(values, dict):
            values = {}

        valid = {}

        for year, value in values.items():
            number = pd.to_numeric(
                value,
                errors="coerce",
            )

            if pd.notna(number) and np.isfinite(number):
                valid[year] = float(number)

        ordered_years = sorted(valid)

        rows.append({
            "metric": metric,
            "status": "FOUND" if ordered_years else "MISSING",
            "years_available": len(ordered_years),
            "fiscal_years": (
                ", ".join(map(str, ordered_years))
                if ordered_years else "—"
            ),
            "latest_value": (
                valid[ordered_years[-1]]
                if ordered_years else None
            ),
        })

    return pd.DataFrame(rows)
