"""Pitch deck extraction. PDF reader adapted from Diligence (MIT)."""
import os
from typing import List

def read_pdfs_to_payload(pdf_paths: List[str]):
    try:
        from pypdf import PdfReader
    except Exception:
        raise RuntimeError('pypdf not installed')
    files = []
    for pdf in pdf_paths:
        try:
            reader = PdfReader(pdf)
        except Exception:
            continue
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ''
            pages.append({'page': i, 'text': text})
        files.append({'name': os.path.basename(pdf), 'path': pdf, 'pages': pages})
    return files


def extract_pitch_metrics(pdf_path):
    import json
    import os
    import re

    from pathlib import Path
    from typing import Literal
    from dotenv import load_dotenv
    from openai import OpenAI
    from pydantic import BaseModel, Field
    from src.prompts import build_pitch_prompt

    class Metric(BaseModel):
        metric: Literal["revenue", "users", "funding"]
        label: str = Field(min_length=1)
        value_text: str = Field(min_length=1)
        period: str | None = None
        status: Literal[
            "actual", "projected", "requested",
            "historical", "unknown"
        ]
        page: int = Field(ge=1, strict=True)
        quote: str = Field(min_length=1)

    class Claim(BaseModel):
        claim: str = Field(min_length=1)
        page: int = Field(ge=1, strict=True)
        quote: str = Field(min_length=1)

    class Extraction(BaseModel):
        metrics: list[Metric]
        claims: list[Claim]

    load_dotenv(".env", override=False)

    pdf_path = Path(pdf_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)

    files = read_pdfs_to_payload([str(pdf_path)])

    if not files or not files[0]["pages"]:
        raise ValueError("Unable to read PDF.")

    pages = {
        p["page"]: p["text"]
        for p in files[0]["pages"]
    }

    unreadable_pages = [
        n for n, text in pages.items()
        if not text.strip()
    ]

    if len(unreadable_pages) == len(pages):
        raise ValueError(
            "No extractable text. OCR is required."
        )

    if sum(map(len, pages.values())) > 70000:
        raise ValueError(
            "PDF exceeds the current text limit."
        )

    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")

    if not api_key or not base_url:
        raise RuntimeError("LLM API is not configured.")

    if base_url.rstrip("/") not in {
        "http://127.0.0.1:31415/v1",
        "https://api.groq.com/openai/v1",
    }:
        raise RuntimeError("Unsupported LLM API endpoint.")

    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=120.0,
        max_retries=0,
    )

    response = client.chat.completions.create(
        model=os.getenv("PITCHGUARD_MODEL", "openai/gpt-oss-20b"),
        max_completion_tokens=5000,
        reasoning_effort="low",
        messages=[
            {
                "role": "user",
                "content": build_pitch_prompt(files)
            }
        ]
    )

    output = (
        response.choices[0].message.content or ""
    ).strip()

    print("Finish reason:", response.choices[0].finish_reason)
    print("Response length:", len(output))

    if response.choices[0].finish_reason == "length":
        raise RuntimeError("LLM output was truncated.")

    if not output:
        raise RuntimeError("LLM returned an empty response.")

    output = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        output
    ).strip()

    raw = json.loads(output)

    metric_aliases = {
        "total_users": "users",
        "registered_users": "users",
        "active_users": "users",
        "monthly_active_users": "users",
        "daily_active_users": "users",
        "paying_users": "users",
        "annual_revenue": "revenue",
        "monthly_revenue": "revenue",
        "annual_revenue_run_rate": "revenue",
        "projected_revenue": "revenue",
        "arr": "revenue",
        "mrr": "revenue",
        "funding_ask": "funding",
        "funding_raised": "funding",
        "previously_raised_funding": "funding",
    }

    if isinstance(raw, dict):
        for item in raw.get("metrics", []):
            if isinstance(item, dict):
                category = item.get("metric")
                if isinstance(category, str):
                    category = re.sub(r"[\s_-]+", "_", category.strip().lower())
                    item["metric"] = metric_aliases.get(
                        category, category
                    )

    extraction = Extraction.model_validate(raw)

    def normalize(text):
        return " ".join(text.split())

    def valid_evidence(item):
        quote = normalize(item.quote)

        return (
            bool(quote)
            and item.page in pages
            and quote in normalize(pages[item.page])
        )

    metrics = []
    claims = []
    rejected = []

    for item in extraction.metrics:

        if not valid_evidence(item):
            rejected.append({
                "metric": item.metric,
                "page": item.page,
                "reason": "Quote not found on cited page"
            })
            continue

        value = normalize(item.value_text)

        if not value or value not in normalize(item.quote):
            rejected.append({
                "metric": item.metric,
                "page": item.page,
                "reason": "Value not found in evidence"
            })
            continue

        metric = item.model_dump()

        notes = []

        period = metric.get("period")

        if period:
            is_date = bool(re.search(
                r"\b(?:19|20)\d{2}\b|"
                r"\bq[1-4]\b|"
                r"\b(?:january|february|march|april|may|june|july|"
                r"august|september|october|november|december)\b",
                period,
                re.IGNORECASE
            ))

            if (
                not is_date
                or normalize(period).casefold()
                not in normalize(item.quote).casefold()
            ):
                metric["period"] = None
                notes.append(
                    "Reporting period could not be verified "
                    "from the cited quotation."
                )

        page_heading = pages[item.page][:150].lower()

        is_timeline = bool(re.search(
            r"\b(milestones?|roadmap|timeline)\b",
            page_heading
        ))

        achievement_confirmed = bool(re.search(
            r"\b(achieved|reached|recorded|reported|completed)\b",
            item.quote,
            re.IGNORECASE
        ))

        if (
            is_timeline
            and metric["status"] in {"actual", "historical"}
            and not achievement_confirmed
        ):
            metric["status"] = "unknown"
            notes.append(
                "Timeline entry does not explicitly confirm achievement."
            )

        if notes:
            metric["validation_notes"] = notes

        metrics.append(metric)

    for item in extraction.claims:

        if valid_evidence(item):
            claims.append(item.model_dump())

        else:
            rejected.append({
                "claim": item.claim,
                "page": item.page,
                "reason": "Quote not found on cited page"
            })

    return {
        "source_file": pdf_path.name,
        "model": response.model,
        "total_pages": len(pages),
        "unreadable_pages": unreadable_pages,
        "metrics": metrics,
        "claims": claims,
        "rejected_evidence": rejected
    }
