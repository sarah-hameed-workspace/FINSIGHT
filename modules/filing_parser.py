import io
import re
import zipfile

from bs4 import BeautifulSoup
from pypdf import PdfReader


# =========================================================
# US 10-K SECTION PATTERNS
# =========================================================

ITEM_PATTERNS = {
    "Item 1: Business": r"ITEM\s+1\.?\s+BUSINESS\b",

    "Item 1A: Risk Factors": (
        r"ITEM\s+1A\.?\s+RISK\s+FACTORS\b"
    ),

    "Item 1B: Unresolved Staff Comments": (
        r"ITEM\s+1B\.?\s+UNRESOLVED\s+STAFF\s+COMMENTS\b"
    ),

    "Item 1C: Cybersecurity": (
        r"ITEM\s+1C\.?\s+CYBERSECURITY\b"
    ),

    "Item 2: Properties": (
        r"ITEM\s+2\.?\s+PROPERTIES\b"
    ),

    "Item 3: Legal Proceedings": (
        r"ITEM\s+3\.?\s+LEGAL\s+PROCEEDINGS\b"
    ),

    "Item 4: Mine Safety": (
        r"ITEM\s+4\.?\s+MINE\s+SAFETY\b"
    ),

    "Item 5: Market Information": (
        r"ITEM\s+5\.?\s+MARKET\s+FOR\s+REGISTRANT"
    ),

    "Item 6: Reserved": (
        r"ITEM\s+6\.?\s+RESERVED\b"
    ),

    "Item 7: Management Discussion and Analysis": (
        r"ITEM\s+7\.?\s+MANAGEMENT.{0,180}?"
        r"DISCUSSION\s+AND\s+ANALYSIS\b"
    ),

    "Item 7A: Quantitative and Qualitative Market Risk": (
        r"ITEM\s+7A\.?\s+QUANTITATIVE.{0,180}?"
        r"QUALITATIVE\s+DISCLOSURES?\s+ABOUT\s+MARKET\s+RISK\b"
    ),

    "Item 8: Financial Statements": (
        r"ITEM\s+8\.?\s+FINANCIAL\s+STATEMENTS"
    ),

    "Item 9: Accounting Disagreements": (
        r"ITEM\s+9\.?\s+CHANGES\s+IN\s+AND\s+DISAGREEMENTS"
    ),

    "Item 9A: Controls and Procedures": (
        r"ITEM\s+9A\.?\s+CONTROLS\s+AND\s+PROCEDURES"
    ),

    "Item 9B: Other Information": (
        r"ITEM\s+9B\.?\s+OTHER\s+INFORMATION"
    ),

    "Item 9C: Foreign Jurisdictions": (
        r"ITEM\s+9C\.?\s+DISCLOSURE\s+REGARDING\s+FOREIGN\s+JURISDICTIONS"
    ),

    "Item 10: Directors and Governance": (
        r"ITEM\s+10\.?\s+DIRECTORS.{0,180}?"
        r"CORPORATE\s+GOVERNANCE"
    ),

    "Item 11: Executive Compensation": (
        r"ITEM\s+11\.?\s+EXECUTIVE\s+COMPENSATION"
    ),

    "Item 12: Security Ownership": (
        r"ITEM\s+12\.?\s+SECURITY\s+OWNERSHIP"
    ),

    "Item 13: Related Transactions": (
        r"ITEM\s+13\.?\s+CERTAIN\s+RELATIONSHIPS"
    ),

    "Item 14: Accounting Fees": (
        r"ITEM\s+14\.?\s+PRINCIPAL\s+ACCOUNTANT"
    ),

    "Item 15: Exhibits": (
        r"ITEM\s+15\.?\s+EXHIBITS"
    ),
}


# =========================================================
# INDIAN ANNUAL REPORT SECTION PATTERNS
# =========================================================

INDIAN_SECTION_PATTERNS = {
    "Company Overview": (
        r"(?:COMPANY\s+OVERVIEW|ABOUT\s+THE\s+COMPANY|"
        r"CORPORATE\s+PROFILE)"
    ),

    "Business Overview": (
        r"(?:BUSINESS\s+OVERVIEW|OUR\s+BUSINESS|"
        r"BUSINESS\s+PROFILE)"
    ),

    "Management Discussion and Analysis": (
        r"MANAGEMENT'?S?\s+DISCUSSION\s+AND\s+ANALYSIS"
    ),

    "Directors' Report": (
        r"(?:DIRECTORS'?|BOARD\s+OF\s+DIRECTORS')\s+REPORT"
    ),

    "Corporate Governance": (
        r"CORPORATE\s+GOVERNANCE(?:\s+REPORT)?"
    ),

    "Risk Management": (
        r"(?:RISK\s+MANAGEMENT|RISK\s+FACTORS|"
        r"ENTERPRISE\s+RISK\s+MANAGEMENT)"
    ),

    "Business Responsibility and Sustainability Report": (
        r"(?:BUSINESS\s+RESPONSIBILITY\s+AND\s+"
        r"SUSTAINABILITY\s+REPORT|BRSR)"
    ),

    "Auditor's Report": (
        r"(?:INDEPENDENT\s+AUDITOR'?S?\s+REPORT|"
        r"AUDITOR'?S?\s+REPORT)"
    ),

    "Standalone Financial Statements": (
        r"STANDALONE\s+FINANCIAL\s+STATEMENTS"
    ),

    "Consolidated Financial Statements": (
        r"CONSOLIDATED\s+FINANCIAL\s+STATEMENTS"
    ),

    "Balance Sheet": (
        r"(?:BALANCE\s+SHEET|STATEMENT\s+OF\s+FINANCIAL\s+POSITION)"
    ),

    "Statement of Profit and Loss": (
        r"(?:STATEMENT\s+OF\s+PROFIT\s+AND\s+LOSS|"
        r"STATEMENT\s+OF\s+PROFIT\s+OR\s+LOSS)"
    ),

    "Cash Flow Statement": (
        r"(?:CASH\s+FLOW\s+STATEMENT|"
        r"STATEMENT\s+OF\s+CASH\s+FLOWS)"
    ),

    "Notes to Financial Statements": (
        r"(?:NOTES\s+TO\s+(?:THE\s+)?FINANCIAL\s+STATEMENTS|"
        r"NOTES\s+FORMING\s+PART\s+OF\s+THE\s+FINANCIAL\s+STATEMENTS)"
    ),

    "Shareholding Pattern": (
        r"SHAREHOLDING\s+PATTERN"
    ),
}


# =========================================================
# INPUT DOCUMENT EXTRACTION
# =========================================================

def _extract_pdf_text(pdf_bytes):
    """Extract readable text from PDF bytes."""

    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))

        pages = []

        for page_number, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text() or ""

                if page_text.strip():
                    pages.append(
                        f"\n--- PAGE {page_number + 1} ---\n"
                        f"{page_text}"
                    )

            except Exception:
                continue

        text = "\n".join(pages)

        if not text.strip():
            raise ValueError(
                "The PDF contains no extractable text. "
                "It may be a scanned document requiring OCR."
            )

        return text

    except Exception as error:
        if isinstance(error, ValueError):
            raise

        raise ValueError(
            f"Could not read the PDF document: {error}"
        )


def _extract_zip_pdf_text(zip_bytes):
    """Extract PDF documents contained inside a ZIP archive."""

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:

            pdf_files = [
                name
                for name in archive.namelist()
                if name.lower().endswith(".pdf")
            ]

            if not pdf_files:
                raise ValueError(
                    "The ZIP archive does not contain a PDF file."
                )

            extracted_documents = []

            for filename in pdf_files:
                try:
                    pdf_bytes = archive.read(filename)

                    extracted_documents.append(
                        f"\n\nDOCUMENT: {filename}\n\n"
                        + _extract_pdf_text(pdf_bytes)
                    )

                except Exception:
                    continue

            if not extracted_documents:
                raise ValueError(
                    "No readable PDF could be extracted from the ZIP archive."
                )

            return "\n".join(extracted_documents)

    except zipfile.BadZipFile:
        raise ValueError("The downloaded ZIP archive is invalid.")


def extract_filing_text(html_content):
    """
    Convert SEC filing HTML or PDF content
    into readable filing text.

    The original function name is retained for app.py compatibility.
    """

    if html_content is None:
        return ""

    # PDF and ZIP downloads are returned as bytes.
    if isinstance(html_content, bytes):

        if html_content.startswith(b"%PDF"):
            return _extract_pdf_text(html_content)

        if html_content.startswith(b"PK"):
            return _extract_zip_pdf_text(html_content)

        # Some servers return text encoded as bytes.
        try:
            html_content = html_content.decode(
                "utf-8",
                errors="replace",
            )

        except Exception:
            raise ValueError(
                "The downloaded filing format is not supported."
            )

    if not isinstance(html_content, str):
        raise TypeError(
            "Filing content must be HTML text or PDF/ZIP bytes."
        )

    # If the content is already plain text, do not
    # interpret it as an HTML document.
    if "<html" not in html_content.lower() and "<body" not in html_content.lower():
        raw_text = html_content

    else:
        soup = BeautifulSoup(
            html_content,
            "html.parser",
        )

        for element in soup([
            "script",
            "style",
            "ix:header",
            "header",
            "ix:hidden",
        ]):
            element.decompose()

        for element in soup.find_all(
            style=re.compile(
                r"display\s*:\s*none|visibility\s*:\s*hidden",
                re.I,
            )
        ):
            element.decompose()

        for element in soup.find_all(
            attrs={"aria-hidden": "true"}
        ):
            element.decompose()

        raw_text = soup.get_text(
            separator="\n",
            strip=True,
        )

    lines = []

    for line in raw_text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    return "\n".join(lines)


# =========================================================
# FILING STATISTICS
# =========================================================

def get_filing_statistics(text):
    words = text.split()

    paragraphs = [
        paragraph
        for paragraph in text.split("\n")
        if paragraph.strip()
    ]

    return {
        "character_count": len(text),
        "word_count": len(words),
        "paragraph_count": len(paragraphs),
    }


# =========================================================
# SECTION DETECTION
# =========================================================

def _find_item_positions(text):
    """Find SEC annual filing item headings."""

    candidates = []

    all_patterns = ITEM_PATTERNS

    for section_name, pattern in all_patterns.items():

        regex = re.compile(
            r"(?im)^[ \t]*(?:" + pattern + r")\b",
        )

        for match in regex.finditer(text):

            candidates.append({
                "name": section_name,
                "start": match.start(),
                "end": match.end(),
            })

    return sorted(
        candidates,
        key=lambda item: item["start"],
    )


def _select_actual_headings(text, candidates):
    """Prefer the final occurrence of each item heading, which is normally the filing body rather than the TOC."""
    selected = []
    ordered = sorted(candidates, key=lambda item: item["start"])

    for section_name in ITEM_PATTERNS:
        matching = [item for item in ordered if item["name"] == section_name]
        if not matching:
            continue
        # SEC 10-Ks commonly repeat item headings in the table of contents.
        # The final matching heading is generally the actual section in the filing body.
        selected.append(matching[-1])

    return sorted(selected, key=lambda item: item["start"])


# =========================================================
# PUBLIC SECTION EXTRACTION FUNCTION
# =========================================================

def extract_10k_sections(clean_text):
    """
    Extract structured sections from US SEC annual filings.

    Original function name retained for app.py compatibility.
    """

    if not clean_text:
        return {}

    candidates = _find_item_positions(clean_text)

    if not candidates:
        return {}

    headings = _select_actual_headings(
        clean_text,
        candidates,
    )

    sections = {}

    for index, heading in enumerate(headings):

        start = heading["end"]

        if index + 1 < len(headings):
            end = headings[index + 1]["start"]
        else:
            end = len(clean_text)

        section_text = clean_text[start:end].strip()

        if len(section_text) >= 100:
            sections[heading["name"]] = section_text

    return sections