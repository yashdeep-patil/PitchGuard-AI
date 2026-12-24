import json

from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
import openai
import dotenv

from pypdf import PdfReader

from src.model_extractor import extract_pitch_metrics
from src.pitch_verify import (
    normalize_value,
    detect_inconsistencies,
    review_claims,
)

from src.pitch_report import render_markdown


SAMPLES = Path(__file__).resolve().parents[1] / "samples"
PDF = SAMPLES / "orbitdesk_pitch_deck.pdf"


def load_sample(filename):

    return json.loads(
        (SAMPLES / filename).read_text(encoding="utf-8")
    )


@pytest.mark.parametrize(
    "text, expected, currency",
    [
        ("USD 500,000", 500000, "usd"),
        ("USD 2M", 2000000, "usd"),
        ("10,000", 10000, None),
        ("2.5 million", 2500000, None),
        ("INR 5 crore", 50000000, "inr"),
    ]
)
def test_numeric_normalization(text, expected, currency):

    assert normalize_value(text) == (
        Decimal(expected),
        currency
    )


def test_invalid_numeric_value():

    assert normalize_value("unknown") is None


def test_sample_inconsistencies():

    data = load_sample("extraction_output.json")

    issues = detect_inconsistencies(data["metrics"])

    assert len(issues) == 2

    assert {issue["metric"] for issue in issues} == {
        "revenue", "users"
    }


def test_same_value_different_format():

    first = {
        "metric": "revenue",
        "label": "Annual revenue",
        "status": "actual",
        "period": "2025",
        "value_text": "USD 1000000",
        "page": 1,
        "quote": "Annual revenue was USD 1000000"
    }

    second = {
        **first,
        "value_text": "USD 1M",
        "page": 2,
        "quote": "Annual revenue was USD 1M"
    }

    assert detect_inconsistencies([first, second]) == []


@pytest.mark.parametrize(
    "metric, label1, label2, status1, status2, period1, period2",
    [
        (
            "revenue", "Annual revenue", "Annual revenue",
            "actual", "projected", "2025", "2025"
        ),
        (
            "revenue", "Annual revenue", "Annual revenue",
            "actual", "actual", "2025", "2026"
        ),
        (
            "users", "Registered users", "Active users",
            "actual", "actual", "2025", "2025"
        ),
        (
            "funding", "Funding", "Funding",
            "requested", "historical", None, None
        ),
    ]
)
def test_incompatible_metrics_are_not_conflicts(
    metric, label1, label2, status1, status2, period1, period2
):

    first = {
        "metric": metric,
        "label": label1,
        "status": status1,
        "period": period1,
        "value_text": "10000" if metric == "users" else "USD 10000",
        "page": 1,
        "quote": "First value"
    }

    second = {
        "metric": metric,
        "label": label2,
        "status": status2,
        "period": period2,
        "value_text": "20000" if metric == "users" else "USD 20000",
        "page": 2,
        "quote": "Second value"
    }

    assert detect_inconsistencies([first, second]) == []


def test_sample_report_summary():

    report = load_sample("analysis.json")

    assert report["summary"]["metrics_extracted"] == 8
    assert report["summary"]["inconsistencies"] == 2
    assert report["summary"]["unsupported_claim_flags"] == 2
    assert report["summary"]["total_issues"] == 4
    assert report["missing_metrics"] == []


def test_all_report_evidence_exists_in_pdf():

    report = load_sample("analysis.json")

    reader = PdfReader(PDF)

    pages = {
        i: " ".join(
            (page.extract_text() or "").split()
        )
        for i, page in enumerate(reader.pages, 1)
    }

    for metric in report["metrics"]:

        assert " ".join(metric["quote"].split()) in pages[
            metric["page"]
        ]

    issues = (
        report["inconsistencies"]
        + report["unsupported_claims"]
    )

    for issue in issues:

        assert issue["evidence"]

        for evidence in issue["evidence"]:

            assert " ".join(
                evidence["quote"].split()
            ) in pages[evidence["page"]]


def mock_llm(monkeypatch, payload):

    monkeypatch.setattr(
        dotenv,
        "load_dotenv",
        lambda *args, **kwargs: True
    )

    monkeypatch.setenv(
        "OPENAI_API_KEY", "mock-test-key"
    )

    monkeypatch.setenv(
        "OPENAI_BASE_URL",
        "http://127.0.0.1:31415/v1/"
    )

    response = SimpleNamespace(
        model="mock-model",
        choices=[
            SimpleNamespace(
                finish_reason="stop",
                message=SimpleNamespace(
                    content=json.dumps(payload)
                )
            )
        ]
    )

    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kwargs: response
            )
        )
    )

    monkeypatch.setattr(
        openai,
        "OpenAI",
        lambda **kwargs: fake_client
    )


def test_fabricated_metric_evidence_rejected(monkeypatch):

    mock_llm(monkeypatch, {
        "metrics": [
            {
                "metric": "revenue",
                "label": "Annual revenue",
                "value_text": "USD 999999",
                "period": "2025",
                "status": "actual",
                "page": 2,
                "quote": "Revenue was USD 999999"
            }
        ],
        "claims": []
    })

    result = extract_pitch_metrics(PDF)

    assert result["metrics"] == []

    assert len(result["rejected_evidence"]) == 1


def test_fabricated_support_rejected(monkeypatch):

    claims = load_sample("extraction_output.json")["claims"]

    mock_llm(monkeypatch, {
        "reviews": [
            {
                "claim_id": 0,
                "status": "supported",
                "reason": "Fabricated research.",
                "supporting_evidence": [
                    {
                        "page": 2,
                        "quote": "Independent research confirms leadership."
                    }
                ]
            }
        ]
    })

    result = review_claims(PDF, claims[:1])

    assert result["reviews"][0]["status"] == "uncertain"
    assert result["reviews"][0]["supporting_evidence"] == []


def test_markdown_report_contains_findings():

    report = load_sample("analysis.json")
    markdown = render_markdown(report)

    assert "Detected Inconsistencies" in markdown
    assert "Unsupported Claim Flags" in markdown
    assert "USD 2,000,000" in markdown
    assert "Page 6" in markdown


@pytest.mark.parametrize(
    "category",
    [
        "registered users",
        "registered_users",
        "REGISTERED-USERS"
    ]
)
def test_metric_category_aliases(monkeypatch, category):

    mock_llm(monkeypatch, {
        "metrics": [
            {
                "metric": category,
                "label": "Registered users",
                "value_text": "10,000",
                "period": "December 2025",
                "status": "actual",
                "page": 3,
                "quote": "Registered users in December 2025: 10,000."
            }
        ],
        "claims": []
    })

    result = extract_pitch_metrics(PDF)

    assert len(result["metrics"]) == 1
    assert result["metrics"][0]["metric"] == "users"
    assert result["rejected_evidence"] == []
