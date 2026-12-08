# Decision readiness | جاهزية ملف القرار الاستثماري

The decision-readiness evaluator is a transparent workflow aid, not an investment score, recommendation, approval, or prediction of success.

## Statuses

- `insufficient_evidence`: no current source-dated observation or estimate is present.
- `conditional`: at least one current sourced record exists, but one or more review attestations remain incomplete.
- `ready_for_human_review`: all five attestations are checked and at least one current sourced record exists. This means only that the file is organized for qualified human review.

## Review attestations

1. Project inputs reviewed.
2. Market evidence reviewed.
3. Regulatory assumptions reviewed.
4. Downside scenarios reviewed.
5. Implementation plan reviewed.

These are user attestations. The software does not independently verify that the review occurred or that it was competent.

## Evidence coverage

The evaluator validates each evidence record and reports counts for sourced records, current/stale sourced records, user inputs, model assumptions, AI interpretations, and distinct publishers. It fails closed on malformed records rather than silently dropping them. Evidence record IDs must be unique within a decision file; duplicate IDs are rejected so repeated copies cannot inflate evidence coverage or publisher counts.

A current record is not necessarily authoritative, representative, accurate, sufficient, or licensed for commercial reuse. Publisher count is descriptive, not a quality score. Freshness is based on source publication date and a configurable age threshold; re-downloading old data does not make it current. Sector-specific freshness policies may need to be stricter.

## Explicit limitations

- No arbitrary weighted score or percentage is produced.
- No source authority or claim-to-source support is certified.
- No legal, regulatory, tax, engineering, or environmental compliance is confirmed.
- No probability of success or investment return is inferred.
- A `ready_for_human_review` result must never be displayed as investment approval or a recommendation to invest.


## Client report inclusion

The advanced PDF and Excel exports include the current decision-file readiness status, current/stale sourced-evidence counts, and the five review attestations held in the user session. Invalid evidence JSON is explicitly labelled as not evaluated. A ready status is exported as human-review-only and must not be presented as investment approval.
