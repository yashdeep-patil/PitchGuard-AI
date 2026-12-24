import json
from pathlib import Path


def build_report(extraction, inconsistencies, claim_review):

    metrics = extraction["metrics"]

    missing = []

    for category in ("revenue", "users"):

        if not any(m["metric"] == category for m in metrics):
            missing.append(category)

    if not any(
        m["metric"] == "funding"
        and m["status"] == "requested"
        for m in metrics
    ):
        missing.append("funding_ask")

    return {
        "source_file": extraction["source_file"],
        "extraction_model": extraction["model"],
        "review_model": claim_review["model"],
        "total_pages": extraction["total_pages"],
        "unreadable_pages": extraction["unreadable_pages"],
        "summary": {
            "metrics_extracted": len(metrics),
            "inconsistencies": len(inconsistencies),
            "claims_reviewed": len(claim_review["reviews"]),
            "unsupported_claim_flags": len(claim_review["issues"]),
            "total_issues": (
                len(inconsistencies)
                + len(claim_review["issues"])
            )
        },
        "metrics": metrics,
        "missing_metrics": missing,
        "inconsistencies": inconsistencies,
        "unsupported_claims": claim_review["issues"],
        "claim_reviews": claim_review["reviews"],
        "rejected_evidence": extraction["rejected_evidence"],
        "limitations": [
            "Analysis is limited to readable PDF text.",
            "Extracted metrics are self-reported by the startup.",
            "Unsupported claims are not necessarily false.",
            "No independent external verification is performed.",
            "Numeric comparison requires compatible metric labels, periods and currencies."
        ]
    }


def render_markdown(report):

    def cell(value):
        return str(value or "Not specified").replace(
            "|", "\\|"
        ).replace("\n", " ")

    lines = [
        "# PitchGuard AI - Pitch Deck Analysis",
        "",
        f"**Document:** {report['source_file']}",
        f"**Extraction model:** {report['extraction_model']}",
        f"**Review model:** {report['review_model']}",
        f"**Total pages:** {report['total_pages']}",
        "",
        "## Executive Summary",
        "",
    ]

    for key, value in report["summary"].items():
        lines.append(
            f"- {key.replace('_', ' ').title()}: {value}"
        )

    lines.extend([
        "",
        "## Extracted Metrics",
        "",
        "| Metric | Value | Period | Status | Page |",
        "|---|---|---|---|---|"
    ])

    for item in report["metrics"]:

        values = [
            item["label"],
            item["value_text"],
            item.get("period"),
            item["status"],
            item["page"]
        ]

        lines.append(
            "| " + " | ".join(map(cell, values)) + " |"
        )

    lines.extend(["", "### Metric Evidence", ""])

    for item in report["metrics"]:

        lines.append(
            f"- **Page {item['page']}**: "
            f"{item['quote']}"
        )

    lines.extend(["", "## Detected Inconsistencies", ""])

    if not report["inconsistencies"]:
        lines.append("No comparable numeric conflicts detected.")

    for index, issue in enumerate(
        report["inconsistencies"], 1
    ):

        lines.extend([
            f"### {index}. {issue['label']}",
            "",
            issue["description"],
            "",
            f"- Severity: {issue['severity']}",
            f"- Numeric difference: {issue['difference']}",
            "",
            "**Page-level evidence:**",
            ""
        ])

        for evidence in issue["evidence"]:

            lines.append(
                f"- Page {evidence['page']}: "
                f'"{evidence["quote"]}"'
            )

        lines.append("")

    lines.extend(["", "## Unsupported Claim Flags", ""])

    if not report["unsupported_claims"]:
        lines.append("No unsupported-claim flags returned.")

    for index, issue in enumerate(
        report["unsupported_claims"], 1
    ):

        lines.extend([
            f"### {index}. {issue['claim']}",
            "",
            f"- Status: {issue['status']}",
            f"- Reason: {issue['reason']}",
            "",
            "**Page-level evidence:**",
            ""
        ])

        for evidence in issue["evidence"]:

            lines.append(
                f'- Page {evidence["page"]}: '
                f'"{evidence["quote"]}"'
            )

        for evidence in issue["supporting_evidence"]:

            lines.append(
                f'- Partial support, page {evidence["page"]}: '
                f'"{evidence["quote"]}"'
            )

        lines.append(
            f"Reviewed pages: {issue['reviewed_pages']}"
        )
        lines.append("")

    lines.extend(["", "## Claim Review Summary", ""])

    for review in report["claim_reviews"]:

        lines.append(
            f"- **{review['status']}**: "
            f"{review['claim']} - {review['reason']}"
        )

    lines.extend(["", "## Claims Requiring Further Review", ""])

    uncertain = [
        review for review in report["claim_reviews"]
        if review["status"] == "uncertain"
    ]

    if uncertain:
        lines.append(
            f"{len(uncertain)} claims could not be conclusively assessed."
        )

        for review in uncertain:
            lines.append("")
            lines.append(f"- Claim: {review['claim']}")
            lines.append(f"- Reason: {review['reason']}")

            for evidence in review["evidence"]:
                lines.append(
                    f"- Page {evidence['page']}: {evidence['quote']}"
                )
    else:
        lines.append("No uncertain claims reported.")

    lines.extend(["", "## Coverage and Limitations", ""])

    lines.append(
        f"- Unreadable pages: {report['unreadable_pages']}"
    )

    lines.append(
        f"- Missing requested metrics: {report['missing_metrics']}"
    )

    lines.append(
        f"- Rejected evidence: {len(report['rejected_evidence'])}"
    )

    for limitation in report["limitations"]:

        lines.append(f"- {limitation}")

    return "\n".join(lines) + "\n"


def write_reports(report, output_dir):

    directory = Path(output_dir)

    directory.mkdir(parents=True, exist_ok=True)

    json_path = directory / "analysis.json"
    markdown_path = directory / "report.md"

    json_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    markdown_path.write_text(
        render_markdown(report),
        encoding="utf-8"
    )

    return json_path, markdown_path
