# PitchGuard-AI
LLM-powered startup pitch deck analysis with metric extraction, inconsistency detection and page-level evidence.
# PitchGuard AI

**LLM-powered startup pitch deck analysis with page-level evidence.**

PitchGuard AI analyzes startup pitch deck PDFs to extract key business metrics, identify conflicting information, and flag claims that lack sufficient supporting evidence within the document.

Developed as an AI/ML internship technical assignment for Venture Launcher.

## Sample Results

| Evaluation | Result |
|---|---:|
| PDF pages processed | 6 |
| Business metrics extracted | 8 |
| Numeric inconsistencies detected | 2 |
| Unsupported claims flagged | 2 |
| Automated tests passed | 20/20 |

The sample uses a fictional startup, OrbitDesk, with deliberately conflicting metrics and unsupported assertions. The included results were generated through actual LLM inference, not manually constructed.

### Sample Files

- [Startup pitch deck PDF](samples/orbitdesk_pitch_deck.pdf)
- [Human-readable analysis report](samples/report.md)
- [Structured JSON analysis](samples/analysis.json)
- [LLM extraction results](samples/extraction_output.json)
- [Inconsistency detection results](samples/inconsistencies.json)
- [Claim verification results](samples/claim_review.json)

## Features

- Page-aware PDF text extraction.
- LLM-based revenue, user count and funding ask extraction.
- Distinguishes actual and projected revenue.
- Distinguishes registered, active and paying users.
- Separates requested funding from previously raised capital.
- Numeric normalization and deterministic inconsistency detection.
- LLM-based unsupported claim assessment.
- Validation of quotations against their cited PDF pages.
- Structured JSON and readable Markdown reports.

## Architecture

```mermaid
flowchart TD
    A[Startup Pitch Deck PDF] --> B[Page-Level PDF Extraction]
    B --> C[LLM Metric and Claim Extraction]
    C --> D[Schema and Evidence Validation]
    D --> E[Numeric Inconsistency Detection]
    D --> F[LLM Claim Review]
    B --> F
    E --> G[Combined Analysis]
    F --> G
    G --> H[JSON Report]
    G --> I[Markdown Report]
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| PDF parsing | PyPDF |
| Language model | GPT-OSS-20B |
| LLM integration | OpenAI-compatible SDK / FreeLLMAPI |
| Schema validation | Pydantic |
| Consistency checks | Python and Decimal |
| Testing | Pytest |
| Output | JSON and Markdown |
| Web interface | Streamlit |

## Installation

Python 3.12 is recommended.

```bash
git clone https://github.com/yashdeep-patil/PitchGuard-AI.git
cd PitchGuard-AI

python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## LLM Configuration

The current implementation uses a locally running FreeLLMAPI gateway.

Ensure FreeLLMAPI is configured with an available provider supporting the selected model.

Create a `.env` file from `.env.example`:

```env
OPENAI_API_KEY=your_freellmapi_key
OPENAI_BASE_URL=http://127.0.0.1:31415/v1/
PITCHGUARD_MODEL=gpt-oss-20b
```

Keep the local gateway running before starting an analysis.

Inference can operate within available provider free-tier quotas. No paid OpenAI subscription or API key is required for the tested configuration.

## Interactive Web Application

PitchGuard AI includes a Streamlit interface for analyzing
startup pitch decks and exploring page-level evidence.

Install the UI dependencies:

```bash
pip install -r requirements-ui.txt
```

Launch the application:

```bash
python -m streamlit run streamlit_app.py
```

Open http://localhost:8501 in your browser.

### Application Modes

- **Sample mode:** Explore genuine, previously generated LLM
  results without an API key.
- **Live analysis:** Upload a PDF and generate a new analysis
  using the configured FreeLLMAPI gateway.

The interface includes metric tables, inconsistency detection,
claim assessment, page-level evidence and downloadable JSON
and Markdown reports.

## Usage

Analyze the included sample pitch deck:

```bash
python pitchguard.py samples/orbitdesk_pitch_deck.pdf
```

Analyze another PDF:

```bash
python pitchguard.py path/to/pitch_deck.pdf --output-dir outputs
```

Generated files:

```text
outputs/
├── analysis.json
└── report.md
```

## Example Findings

### Extracted Funding Ask

| Metric | Value | Page |
|---|---|---:|
| Current seed funding requested | USD 2,000,000 | 5 |
| Previously raised funding | USD 300,000 | 5 |

### Revenue Inconsistency

The sample deck contains two different actual annual revenue figures for 2025.

| Page | Reported revenue |
|---|---:|
| 2 | USD 500,000 |
| 4 | USD 750,000 |

Difference: USD 250,000.

Evidence:

- Page 2: "Actual annual revenue in 2025 was USD 500,000."
- Page 4: "Actual annual revenue in 2025 was USD 750,000."

### User Count Inconsistency

| Page | Registered users, December 2025 |
|---|---:|
| 3 | 10,000 |
| 4 | 15,000 |

Difference: 5,000 registered users.

### Unsupported Claim

Claim from page 6:

> Our platform reduces operating costs by 70%.

The model flagged this claim because the reviewed document provides no supporting data or evidence beyond the assertion itself.

Unsupported claims are not classified as false.

## Validation and Testing

Install development dependencies:

```bash
pip install -r requirements-dev.txt
```

Run the automated test suite:

```bash
python -m pytest tests -v
```

The 20 tests cover:

- Numeric normalization.
- Numeric inconsistency detection.
- Equivalent numeric representations.
- Separation of incompatible metric periods and categories.
- Page-level evidence validation.
- Rejection of fabricated LLM citations.
- Report generation and sample-result validation.

The test suite uses saved sample results and mocked LLM responses. No live API calls are required.

## Project Structure

```text
PitchGuard-AI/
├── src/
│   ├── model_extractor.py
│   ├── prompts.py
│   ├── pitch_verify.py
│   └── pitch_report.py
├── tests/
│   └── test_pitchguard.py
├── samples/
│   ├── orbitdesk_pitch_deck.pdf
│   ├── extraction_output.json
│   ├── inconsistencies.json
│   ├── claim_review.json
│   ├── analysis.json
│   └── report.md
├── pitchguard.py
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── .env.example
├── .gitignore
├── LICENSE
└── README.md
```

## Real-World Evaluation

The pipeline was additionally tested using the publicly
available Buffer pitch deck containing 13 pages.

The application successfully completed live extraction,
claim review and report generation. The evaluation exposed
limitations in metric completeness, timeline interpretation,
provider token limits and supporting-evidence assessment.

These findings motivated category normalization, more explicit
extraction prompts, reporting-context validation and conservative
handling of uncertain claims.

The controlled OrbitDesk evaluation remains the reproducible
reference test included in this repository.

## Limitations

- The current version analyzes extractable PDF text. OCR and image-only charts are not supported.
- Numeric comparison depends on compatible metric labels, reporting periods, statuses and currencies.
- Documents exceeding the configured text limit are rejected.
- Claims are assessed against the provided document, without independent external verification.
- LLM responses may vary between runs.
- Free provider availability and rate limits may affect live inference.
- Document text may be transmitted to the configured LLM provider. Only analyze documents that you are authorized to share.

## Implementation and Attribution

PitchGuard AI adapts the page-level PDF extraction approach from [Diligence](https://github.com/beastofbayarea/diligence), distributed under the MIT License.

Assignment-specific contributions include:

- FreeLLMAPI integration.
- Structured business metric extraction.
- Numeric normalization and inconsistency detection.
- Document-grounded claim assessment.
- Page-level quotation validation.
- Combined analysis reports and command-line workflow.
- Synthetic evaluation dataset and automated tests.

The adaptation was developed with AI-assisted coding and locally tested by Yashdeep Patil.

## Author

**Yashdeep Patil**

[GitHub](https://github.com/yashdeep-patil)

## License

MIT License. See [LICENSE](LICENSE) for details and upstream copyright information.
