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

    load_dotenv(".env", override=True)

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
        raise RuntimeError("FreeLLMAPI is not configured.")

    if base_url.rstrip("/") != "http://127.0.0.1:31415/v1":
        raise RuntimeError("Expected the local FreeLLMAPI gateway.")

    client = OpenAI(
        api_key=api_key,
        base_url=base_url,
        timeout=120.0,
        max_retries=0,
    )

    response = client.chat.completions.create(
        model=os.getenv("PITCHGUARD_MODEL", "gpt-oss-20b"),
        max_completion_tokens=8192,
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

    extraction = Extraction.model_validate(
        json.loads(output)
    )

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

        metrics.append(item.model_dump())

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
