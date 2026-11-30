# Input adaptation before evaluation

The original QAMPARI BM25 members contain 990 development and 983 test rows, each with 200 contexts. The experiment retains every row and takes its first 100 candidates. It does not replace the absent rows to reach the 1,000-per-split count described by the original benchmark website.

Before any context-selection or coverage score was computed, schema checks stopped on a missing exact alias-map key, an empty answer group, and the initially assumed cohort count. Their private diagnostics remain preserved. The protocol was corrected before its scientific seal:

- Keep the original `answers` order. Use an exact alias-map key, otherwise a unique Unicode-normalized alphanumeric key, otherwise the canonical answer alone. No fuzzy semantic matching or outcome-based repair.
- Keep all nonempty aliases, the matched map key and canonical string, deduplicated. Retain the mapping route for every original group.
- Remove wholly empty groups while retaining their records; fail if an entire query is empty. Five development and six test groups are empty. No query was removed.
- Record all exact, normalized and canonical-only routes in `data/preflight.json`. The fallback groups and automatic token matching limit the meaning of answer recall.

All 990 development query IDs and exact question strings match the separate 1,000-query RVR ground-truth release. The 983 test IDs have no overlap with that file. The RVR file is used only for this identity check; none of its gold passages is added to candidate pools.

The native selected-function check uses RVR's supported `answer_list` input format populated from these same fixed groups. It compares context selection on the original BM25 pools, not RVR's trained retriever outputs or a full end-to-end model run. Oracle policies use the same gold-match information. Public derived records retain IDs, annotation groups and coverage results; the cached passage corpus and unlicensed RVR source remain excluded.
