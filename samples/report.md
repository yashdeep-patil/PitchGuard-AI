# PitchGuard AI - Pitch Deck Analysis

**Document:** orbitdesk_pitch_deck.pdf
**Extraction model:** openai/gpt-oss-20b
**Review model:** openai/gpt-oss-20b
**Total pages:** 6

## Executive Summary

- Metrics Extracted: 8
- Inconsistencies: 2
- Claims Reviewed: 2
- Unsupported Claim Flags: 2
- Total Issues: 4

## Extracted Metrics

| Metric | Value | Period | Status | Page |
|---|---|---|---|---|
| Annual revenue | USD 500,000 | 2025 | actual | 2 |
| Projected annual revenue | USD 1,200,000 | 2026 | projected | 2 |
| Annual revenue | USD 750,000 | 2025 | actual | 4 |
| Registered users | 10,000 | December 2025 | actual | 3 |
| Monthly active users | 4,000 | December 2025 | actual | 3 |
| Registered users | 15,000 | December 2025 | actual | 4 |
| Seed funding requested | USD 2,000,000 | Not specified | requested | 5 |
| Previously raised funding | USD 300,000 | Not specified | historical | 5 |

### Metric Evidence

- **Page 2**: Actual annual revenue in 2025 was USD 500,000.
- **Page 2**: Projected annual revenue for 2026 is USD 1,200,000.
- **Page 4**: Actual annual revenue in 2025 was USD 750,000.
- **Page 3**: Registered users in December 2025: 10,000.
- **Page 3**: Monthly active users in December 2025: 4,000.
- **Page 4**: Registered users in December 2025: 15,000.
- **Page 5**: Current seed funding requested: USD 2,000,000.
- **Page 5**: Previously raised funding: USD 300,000.

## Detected Inconsistencies

### 1. Annual revenue

Conflicting Annual revenue values: USD 500,000 on page 2 and USD 750,000 on page 4.

- Severity: high
- Numeric difference: 250000

**Page-level evidence:**

- Page 2: "Actual annual revenue in 2025 was USD 500,000."
- Page 4: "Actual annual revenue in 2025 was USD 750,000."

### 2. Registered users

Conflicting Registered users values: 10,000 on page 3 and 15,000 on page 4.

- Severity: high
- Numeric difference: 5000

**Page-level evidence:**

- Page 3: "Registered users in December 2025: 10,000."
- Page 4: "Registered users in December 2025: 15,000."


## Unsupported Claim Flags

### 1. OrbitDesk is the number one workspace automation platform in Asia.

- Status: unsupported
- Reason: No supporting data or evidence beyond the claim itself.

**Page-level evidence:**

- Page 6: "OrbitDesk is the number one workspace automation platform in Asia."
Reviewed pages: [1, 2, 3, 4, 5, 6]

### 2. Our platform reduces operating costs by 70%.

- Status: unsupported
- Reason: No supporting data or evidence beyond the claim itself.

**Page-level evidence:**

- Page 6: "Our platform reduces operating costs by 70%."
Reviewed pages: [1, 2, 3, 4, 5, 6]


## Claim Review Summary

- **unsupported**: OrbitDesk is the number one workspace automation platform in Asia. - No supporting data or evidence beyond the claim itself.
- **unsupported**: Our platform reduces operating costs by 70%. - No supporting data or evidence beyond the claim itself.

## Coverage and Limitations

- Unreadable pages: []
- Missing requested metrics: []
- Rejected evidence: 0
- Analysis is limited to readable PDF text.
- Extracted metrics are self-reported by the startup.
- Unsupported claims are not necessarily false.
- No independent external verification is performed.
- Numeric comparison requires compatible metric labels, periods and currencies.
