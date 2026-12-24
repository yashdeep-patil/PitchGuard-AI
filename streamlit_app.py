import hashlib
import json
import tempfile

from pathlib import Path

import streamlit as st

from pitchguard import analyze
from src.pitch_report import render_markdown


st.set_page_config(
    page_title="PitchGuard AI",
    page_icon=":shield:",
    layout="wide"
)

st.title("PitchGuard AI")
st.caption(
    "LLM-powered startup pitch deck analysis "
    "with page-level evidence"
)

ROOT = Path(__file__).resolve().parent

with st.sidebar:

    st.header("Analysis Workspace")

    mode = st.radio(
        "Choose analysis mode",
        ["View sample results", "Analyze a PDF"]
    )

    st.divider()

    st.subheader("Technology")

    st.write("LLM: GPT-OSS-20B")
    st.write("PDF parser: PyPDF")
    st.write("Validation: Pydantic")
    st.write("Inference: Groq / OpenAI-compatible API")

    st.divider()

    st.caption(
        "Unsupported claims require further investigation. "
        "They are not automatically false."
    )


report = None

if mode == "View sample results":

    st.info(
        "Viewing previously generated LLM results "
        "for the synthetic OrbitDesk pitch deck. "
        "No API calls are made in this mode."
    )

    sample_file = ROOT / "samples" / "analysis.json"

    report = json.loads(
        sample_file.read_text(encoding="utf-8")
    )

    st.download_button(
        "Download sample pitch deck",
        data=(ROOT / "samples" / "orbitdesk_pitch_deck.pdf").read_bytes(),
        file_name="orbitdesk_pitch_deck.pdf",
        mime="application/pdf"
    )

else:

    uploaded = st.file_uploader(
        "Upload a startup pitch deck",
        type=["pdf"]
    )

    st.caption(
        "Live analysis requires a configured LLM API. "
        "Document text may be sent to the configured LLM provider."
    )

    if uploaded is not None:

        content = uploaded.getvalue()

        document_id = hashlib.sha256(content).hexdigest()

        if st.button(
            "Analyze Pitch Deck",
            type="primary",
            use_container_width=True
        ):

            st.session_state.pop("analysis_report", None)
            st.session_state.pop("document_id", None)

            try:

                with st.spinner(
                    "Extracting metrics and checking evidence..."
                ):

                    with tempfile.TemporaryDirectory() as directory:

                        filename = Path(
                            uploaded.name.replace("\\", "/")
                        ).name

                        pdf_path = Path(directory) / filename

                        pdf_path.write_bytes(content)

                        result = analyze(pdf_path)

                st.session_state["analysis_report"] = result
                st.session_state["document_id"] = document_id

                st.success("Analysis completed successfully.")

            except Exception as exc:

                from pydantic import ValidationError
                from openai import RateLimitError

                if isinstance(exc, ValidationError):

                    st.error("The LLM returned an invalid response structure.")

                    details = [
                        {
                            "field": ".".join(map(str, error["loc"])),
                            "error": error["type"]
                        }
                        for error in exc.errors()
                    ]

                    st.json(details)

                elif isinstance(exc, RateLimitError):

                    st.warning(
                        "Provider rate limit reached. "
                        "Wait for the quota to reset before retrying."
                    )

                else:

                    st.error(
                        f"Analysis failed: {type(exc).__name__}"
                    )

        if st.session_state.get("document_id") == document_id:

            report = st.session_state.get("analysis_report")


if report is not None:

    summary = report["summary"]

    st.divider()

    st.subheader(report["source_file"])

    a, b, c, d = st.columns(4)

    a.metric("Pages analyzed", report["total_pages"])
    b.metric("Metrics extracted", summary["metrics_extracted"])
    c.metric("Inconsistencies", summary["inconsistencies"])
    d.metric(
        "Unsupported claims",
        summary["unsupported_claim_flags"]
    )

    if report["unreadable_pages"]:

        st.warning(
            "Some PDF pages contained no extractable text: "
            + str(report["unreadable_pages"])
        )

    if report["missing_metrics"]:

        st.warning(
            "Missing metrics: "
            + ", ".join(report["missing_metrics"])
        )

    metrics_tab, issues_tab, claims_tab, report_tab = st.tabs([
        "Extracted Metrics",
        "Inconsistencies",
        "Claim Review",
        "Full Report"
    ])

    with metrics_tab:

        st.subheader("Business Metrics")

        metrics = [
            {
                "Category": item["metric"].title(),
                "Metric": item["label"],
                "Value": item["value_text"],
                "Period": item["period"] or "Not specified",
                "Status": item["status"],
                "Page": item["page"]
            }
            for item in report["metrics"]
        ]

        if metrics:

            st.dataframe(
                metrics,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No metrics were extracted.")

        st.subheader("Source Evidence")

        for item in report["metrics"]:

            with st.expander(
                f"{item['label']} | Page {item['page']}"
            ):

                st.text(item["quote"])

    with issues_tab:

        st.subheader("Numeric Inconsistencies")

        if not report["inconsistencies"]:

            st.info("No comparable numeric conflicts detected.")

        for issue in report["inconsistencies"]:

            st.error(issue["description"])

            st.write(
                "Numeric difference:",
                issue["difference"]
            )

            for evidence in issue["evidence"]:

                st.markdown(f"**Page {evidence['page']}**")
                st.text(evidence["quote"])

            st.divider()

    with claims_tab:

        st.subheader("Claim Assessment")

        if not report["claim_reviews"]:

            st.info("No factual claim candidates were extracted.")

        for claim in report["claim_reviews"]:

            with st.container(border=True):

                status = claim["status"]

                if status in {"unsupported", "partially_supported"}:

                    st.warning(status.replace("_", " ").title())

                elif status == "supported":

                    st.success("Supported within the deck")

                else:

                    st.info("Uncertain")

                st.text(claim["claim"])

                st.write("Reason:", claim["reason"])

                for evidence in claim["evidence"]:

                    st.markdown(f"**Page {evidence['page']}**")
                    st.text(evidence["quote"])

                for evidence in claim["supporting_evidence"]:

                    st.markdown(
                        f"**Supporting evidence - "
                        f"Page {evidence['page']}**"
                    )

                    st.text(evidence["quote"])

                st.caption(
                    "Reviewed pages: "
                    + str(claim["reviewed_pages"])
                )

    with report_tab:

        st.markdown(render_markdown(report))

    st.divider()

    st.subheader("Export Analysis")

    left, right = st.columns(2)

    left.download_button(
        "Download JSON Report",
        data=json.dumps(report, indent=2, ensure_ascii=False),
        file_name="pitchguard_analysis.json",
        mime="application/json",
        use_container_width=True
    )

    right.download_button(
        "Download Markdown Report",
        data=render_markdown(report),
        file_name="pitchguard_report.md",
        mime="text/markdown",
        use_container_width=True
    )

    with st.expander("Analysis limitations"):

        for limitation in report["limitations"]:

            st.write("- " + limitation)
