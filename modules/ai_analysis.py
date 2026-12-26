import os
import re
import json
from dotenv import load_dotenv
from google import genai


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


# =========================================================
# GEMINI CONNECTION
# =========================================================

def get_gemini_client():
    if not GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is missing from your .env file."
        )

    return genai.Client(api_key=GEMINI_API_KEY)


def generate_response(prompt):
    client = get_gemini_client()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )

    answer = getattr(response, "text", None)

    if not answer:
        raise RuntimeError("Gemini returned an empty response.")

    return answer.strip()


# =========================================================
# FINANCIAL CONTEXT
# =========================================================

def _prepare_financial_context(
    financial_df=None,
    ratios_df=None,
):
    parts = []

    if financial_df is not None and not financial_df.empty:
        parts.append(
            "SEC-EXTRACTED FINANCIAL DATA (USD unless stated otherwise):\n"
            + financial_df.to_string()
        )

    if ratios_df is not None and not ratios_df.empty:
        parts.append(
            "\nPYTHON-CALCULATED FINANCIAL RATIOS:\n"
            + ratios_df.round(3).to_string()
        )

    return (
        "\n\n".join(parts)
        if parts
        else "No financial data was supplied."
    )


# =========================================================
# FILING CONTEXT
# =========================================================

def prepare_filing_context(
    filing_text,
    sections=None,
    max_characters=65000,
    selected_section=None,
):
    """
    Build a balanced context from important filing sections.
    """

    if not sections:
        return (filing_text or "")[:max_characters]

    priority_order = [
        "Item 1A: Risk Factors",
        "Item 7: Management Discussion and Analysis",
        "Item 8: Financial Statements",
        "Item 3: Legal Proceedings",
        "Item 7A: Quantitative and Qualitative Market Risk",
        "Item 1: Business",
        "Item 1C: Cybersecurity",
        "Item 9A: Controls and Procedures",
        "Item 2: Properties",
        "Item 5: Market Information",
        "Item 9B: Other Information",
    ]

    selected = [
        name
        for name in priority_order
        if name in sections
    ]
    if selected_section and selected_section in sections:
        selected = [selected_section] + [
            name for name in selected if name != selected_section
        ]

    if not selected:
        selected = list(sections.keys())

    weights = {
        "Item 1A: Risk Factors": 1.6,
        "Item 7: Management Discussion and Analysis": 1.5,
        "Item 8: Financial Statements": 1.5,
        "Item 3: Legal Proceedings": 1.0,
        "Item 7A: Quantitative and Qualitative Market Risk": 1.0,
        "Item 1: Business": 1.0,
    }

    total_weight = sum(
        weights.get(name, 0.7)
        for name in selected
    )

    parts = []
    remaining = max_characters

    for name in selected:

        header = f"\n\n===== {name} =====\n"
        remaining -= len(header)

        if remaining <= 0:
            break

        allocation = int(
            max_characters
            * weights.get(name, 0.7)
            / total_weight
        )

        excerpt = (
            sections.get(name) or ""
        )[:min(allocation, remaining)]

        parts.append(header + excerpt)
        remaining -= len(excerpt)

    return "\n".join(parts)


# =========================================================
# EVIDENCE RULES
# =========================================================

def _evidence_instructions():
    return """
EVIDENCE AND ACCURACY RULES

- Use only the supplied SEC filing context for company disclosures.
- Use supplied Python financial tables for numerical analysis.
- Never invent figures, dates, products, legal cases or disclosures.
- Distinguish clearly between company disclosure and your interpretation.
- Do not claim correlation proves causation.
- Do not present an inference as a confirmed fact.
- Do not invent probabilities, financial figures or page numbers.
- Cite relevant filing items such as [Item 1A] or [Item 7].
- Do not make buy, sell or price-target recommendations.
- If evidence is insufficient, say so.
- Do not claim to have reviewed material outside the supplied context.
"""


# =========================================================
# RISK ANALYSIS
# =========================================================

def analyze_filing(
    filing_text,
    sections=None,
    company_name="Company",
    financial_df=None,
    ratios_df=None,
    selected_section=None,
):
    """
    Generate an investor-oriented filing and risk assessment.
    """

    filing_context = prepare_filing_context(
        filing_text,
        sections,
        max_characters=65000,
        selected_section=selected_section,
    )

    financial_context = _prepare_financial_context(
        financial_df,
        ratios_df,
    )

    prompt = f"""
You are a professional equity research analyst reviewing an SEC Form 10-K.

COMPANY: {company_name}

{_evidence_instructions()}

Prepare a focused research assessment using the following structure.

## 1. Executive Overview

Explain the business, financial direction and important uncertainties
in no more than 120 words.

## 2. Key Risk Assessment

Identify up to FIVE material risk areas supported by the filing.

Do not force five if fewer are adequately supported.

For every risk use:

### Risk title

**Exposure assessment:** High / Moderate / Limited / Unable to assess.

This is your analytical judgement, not an official SEC or company rating.

**Company disclosure:**
What the company actually disclosed.

**Why investors should care:**
Explain the business relevance.

**Potential impact:**
Describe possible operational or financial consequences.
Do not present possibilities as actual outcomes.

**Evidence:**
Identify the relevant SEC filing item.

Avoid repeating the same risk under different titles.

## 3. Financial Warning Signals

Identify up to FOUR meaningful movements in the supplied financial data.

For each include:

- Metric.
- Actual figures.
- Comparison period.
- Why the movement may matter.
- Whether the statement is a reported fact or interpretation.

Never invent figures or causes.

A movement is not automatically a warning signal.
Explain its significance carefully.

## 4. Legal and Regulatory Exposure

Summarise material legal or regulatory matters present in the filing.

Do not exaggerate their financial consequences.

## 5. Overall Assessment

Provide a balanced conclusion.
Separate strengths from uncertainties.
Do not issue an investment rating.

## 6. Information Limitations

Identify important information not available in the supplied context.

Keep the report under approximately 1,200 words.

FILING CONTEXT:
{filing_context}

FINANCIAL DATA:
{financial_context}
"""

    return generate_response(prompt)


# =========================================================
# SECTION SUMMARIES
# =========================================================

def summarize_filing_section(
    section_name,
    section_text,
    company_name="Company",
):
    """
    Generate structured summaries of individual filing sections.
    """

    if not section_text:
        return "No extracted text is available for this section."

    section_context = section_text[:24000]

    prompt = f"""
You are a financial research analyst explaining an SEC 10-K filing.

Company: {company_name}
Filing section: {section_name}

{_evidence_instructions()}

Explain this section using the following format.

## Section Overview

Explain its purpose and main message in 2-3 sentences.

## Key Disclosures

Provide 5-8 concise bullet points.

Use specific facts from the supplied text.

## Investor Relevance

Explain why these disclosures may matter to investors.

## Important Figures and Dates

List material figures, percentages and dates.
If none are identified, state that.

## What to Watch

Mention up to three relevant developments or uncertainties,
only when supported by the filing.

RULES:

- Never invent information.
- Do not repeat the entire section.
- Separate disclosure from interpretation.
- Identify the filing section.
- Keep the response under 600 words.
- Mention if the supplied extract appears incomplete.

SECTION TEXT:
{section_context}
"""

    return generate_response(prompt)


# =========================================================
# ASK AI
# =========================================================

def ask_filing_question(
    question,
    filing_text,
    sections=None,
    company_name="Company",
    financial_df=None,
    ratios_df=None,
    chat_history=None,
):
    """
    Answer questions using filing and financial context.
    """

    filing_context = prepare_filing_context(
        filing_text,
        sections,
        max_characters=50000,
    )

    financial_context = _prepare_financial_context(
        financial_df,
        ratios_df,
    )

    history_context = ""

    if chat_history:
        history_lines = []

        for message in chat_history[-8:]:
            role = message.get("role", "user").upper()
            content = message.get("content", "")

            history_lines.append(
                f"{role}: {content[:1500]}"
            )

        history_context = "\n".join(history_lines)

    prompt = f"""
You are the FINSIGHT SEC filing and financial research assistant.

Company: {company_name}

Previous conversation:
{history_context or "No previous conversation."}

Current user question:
{question}

{_evidence_instructions()}

Answer the current question directly.

Use this structure where relevant:

## Direct Answer

Answer the question clearly.

## Supporting Evidence

Use relevant filing disclosures and financial figures.

## Investor Interpretation

Explain what the information may mean.

## Filing Reference

Identify relevant SEC filing items.

## Important Limitation

Mention missing information if relevant.

Avoid unnecessary general explanations.
Do not repeat previous answers unless necessary.

FILING CONTEXT:
{filing_context}

FINANCIAL DATA:
{financial_context}
"""

    return generate_response(prompt)


# =========================================================
# INTELLIGENT FOLLOW-UP QUESTIONS
# =========================================================

def generate_follow_up_questions(
    question,
    answer,
    company_name="Company",
    chat_history=None,
    sections=None,
):
    """
    Generate context-specific suggested follow-up questions.
    """

    history_context = ""

    if chat_history:
        history_lines = []

        for message in chat_history[-8:]:
            role = message.get("role", "user").upper()
            content = message.get("content", "")

            history_lines.append(
                f"{role}: {content[:1200]}"
            )

        history_context = "\n".join(history_lines)

    available_sections = (
        "\n".join(sections.keys())
        if sections
        else "Section information unavailable."
    )

    prompt = f"""
You are generating useful follow-up research questions
for a financial research platform called FINSIGHT.

Company: {company_name}

Latest user question:
{question}

Latest AI answer:
{answer[:5000]}

Conversation:
{history_context}

Available filing sections:
{available_sections}

Generate exactly THREE follow-up questions.

Requirements:

1. Questions must be directly relevant to the current discussion.
2. Avoid repeating the original question.
3. Help the user investigate the company's business, financials,
   risks, strategy or disclosures more deeply.
4. Use the available filing sections where relevant.
5. Make each question clear and specific.
6. Do not invent company facts.

Return ONLY valid JSON in this exact structure:

{{
    "questions": [
        "First question?",
        "Second question?",
        "Third question?"
    ]
}}
"""

    try:

        response = generate_response(prompt)

        # Remove Markdown code fences if Gemini includes them.
        cleaned = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            response.strip(),
            flags=re.I,
        )

        result = json.loads(cleaned)

        questions = result.get("questions", [])

        valid_questions = [
            str(item).strip()
            for item in questions
            if str(item).strip()
        ]

        return valid_questions[:3]

    except Exception:
        return [
            f"What are the main financial trends for {company_name}?",
            f"What are the most important risks disclosed by {company_name}?",
            f"What should investors monitor in the next reporting period?",
        ]