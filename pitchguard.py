import argparse
from pathlib import Path

from src.model_extractor import extract_pitch_metrics
from src.pitch_verify import detect_inconsistencies, review_claims
from src.pitch_report import build_report, write_reports


def analyze(pdf_path):

    pdf = Path(pdf_path)

    if not pdf.is_file():
        raise FileNotFoundError(pdf)

    if pdf.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    print("[1/4] Extracting metrics and claims...")

    extraction = extract_pitch_metrics(pdf)

    if (
        extraction.get("rejected_evidence")
        and not extraction.get("metrics")
        and not extraction.get("claims")
    ):
        raise RuntimeError(
            "All extracted evidence failed validation. "
            "Please retry the analysis."
        )

    print("[2/4] Detecting inconsistencies...")

    inconsistencies = detect_inconsistencies(
        extraction["metrics"]
    )

    print("[3/4] Reviewing unsupported claims...")

    claim_review = review_claims(
        pdf,
        extraction["claims"]
    )

    print("[4/4] Preparing final analysis...")

    return build_report(
        extraction,
        inconsistencies,
        claim_review
    )


def main():

    parser = argparse.ArgumentParser(
        description="PitchGuard AI - Startup Pitch Deck Analyzer"
    )

    parser.add_argument(
        "pdf",
        help="Path to the startup pitch deck PDF"
    )

    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Directory for JSON and Markdown reports"
    )

    args = parser.parse_args()

    report = analyze(args.pdf)

    json_path, markdown_path = write_reports(
        report,
        args.output_dir
    )

    print("\nAnalysis completed successfully.")

    for key, value in report["summary"].items():

        print(f"{key}: {value}")

    print(f"\nJSON report: {json_path}")
    print(f"Markdown report: {markdown_path}")


if __name__ == "__main__":
    main()
