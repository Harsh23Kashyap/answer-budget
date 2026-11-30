# Answer Budget — prospective context-selection protocol

Status: fixed before scoring any development/test context-selection outcome. Dataset acquisition, schema inspection and source reading are permitted before this seal. No model is trained or queried.

## Question and claim boundary

Does deduplicating the released RVR answer-first oracle context selector recover useful document slots and improve answer-group coverage under a fixed context budget?

The selected RVR source appends the highest-scored matching document for each answer group. Several groups may append the same document before the M-entry limit. This study tests that source behavior on real released QAMPARI BM25 pools, its deduplicated continuation, and relevant controls. It does not evaluate RVR's trained dense retrievers, Qwen verification, a new retrieval round, or the 25.9-million-passage corpus. Oracle results are optimistic gold-access analyses, not deployable policies. Basic marginal-coverage greedy selection is a control, not a claimed new algorithm.

## Immutable inputs and cohorts

- RVR source: `timchen0618/RVR`, commit `6c8b2a217c253c9c0fcf09cace73e8493033b37e`. Selected private native functions and their source identities are recorded separately. No provider/model initializer or CLI driver is executed.
- Original QAMPARI official `qampari_with_contexts.zip`, 9,191,367,104 bytes, ETag `"f8a09c986ada9c6a8d4454384263fb15-536"`. Read only the nested `qampari_preds/qampari_fid_bm25.zip` development and test members using checked HTTP ranges. Record member CRC32 and SHA-256 before evaluation. The complete archive and training data are excluded.
- Use every query in `full_dev_data.jsonl.gz` and `full_test_data.jsonl.gz`, fixed at 990 development and 983 test queries after schema-only member inventory. Fail on a different count, missing query identity/question/answer groups, fewer than 100 contexts, unparseable/nonfinite scores, or conflicting text for a repeated document ID within a query. Record all exclusions; do not silently replace a failed cohort.
- Keep publisher candidate order as the retrieval ranking. Take its first 100 contexts as the fixed pool. Explicit score sorting used by native oracle selection is stable descending, matching the released function; non-oracle rank controls use publisher ranking. Retain both values.
- The separate RVR 1,000-query ground-truth file is for identity/alignment checks only, not additional positive passages. No gold documents are injected into candidate pools.
- Development is descriptive and not a tuning source for this fixed implementation. Test is the primary evaluation split. Do not choose a favorable subset, threshold, parameter or budget after inspecting results.

## Answer matching and verification boundary

Each answer group is one entity with its publisher aliases; matching any nonempty alias counts once for that group. Use the released case-insensitive Unicode NFD token-sequence matching behavior on passage text, not titles. Preserve group ordering. The selected native oracle pipeline also includes `answer_text` in groups; the experiment uses the original input's available canonical string/aliases consistently and records the mapping. The original `answers` list defines group order. Use its exact `ans_mappings` key when available, otherwise a unique matching key after Unicode NFD casefolding and alphanumeric-only normalization; otherwise use the canonical answer alone. A mapped group includes nonempty publisher aliases, its matched mapping key and the canonical string, deduplicated. Retain every group’s adapter route; no fuzzy or outcome-based mapping. Empty strings are ignored by matching. Wholly empty groups are removed with their original adapter record and counts; fail if a query has no valid group. Non-string entries fail preflight. A token match is an automatic coverage proxy and may match incidental mentions or ambiguous aliases. It is not an independent human relevance judgment.

The oracle-positive set consists of candidate passages matching at least one answer group. Every oracle method receives the same candidate pool, scores and answer-match matrix. Non-oracle methods see only ranking, titles and passage tokens; answer groups/matches are used solely for their evaluation.

## Methods and budgets

Evaluate M = 1, 3, 6 and 12 document slots for each query and method. No method can retrieve a new passage outside its fixed 100-document pool.

1. **Rank first:** first M distinct passage IDs in publisher order, without verification.
2. **Title diverse:** first M distinct IDs with distinct normalized titles, without verification; do not fill rejected same-title slots.
3. **Lexical MMR:** choose distinct IDs greedily, maximizing 0.7 times normalized rank relevance (1 - rank/100) minus 0.3 times maximum Jaccard token-set overlap with selected passages. The first passage has zero redundancy. Stable publisher-rank tie break. No gold access.
4. **Oracle rank first:** take first M distinct oracle-positive IDs in descending score order.
5. **Native answer first:** for each answer group in publisher order, append its highest-scored positive matching passage; stop after M list entries, including repeated IDs. Sort the selected list descending by score for concatenation, matching the released selector. Keep duplicates visible and charge every occupied slot.
6. **Deduplicated answer first:** the same scan, but skip an ID already selected and continue through answer groups until M distinct IDs are selected or groups are exhausted. Re-sort by score for concatenation. Do not search lower-ranked alternatives within a group or backfill arbitrary passages.
7. **Marginal coverage oracle:** a standard strong greedy control choosing a distinct positive passage that adds the largest number of not-yet-covered answer groups; tie break by descending score then stable candidate rank. Stop at M or when no positive gain remains.

The deduplicated selector is an engineering correction to the optional native path. Its win against a duplicate-producing baseline is not evidence of superiority to a strong oracle or a new retrieval algorithm. Report any strong-control gap. Lexical MMR and title diversity are separate deployable context-packing controls; their performance does not establish downstream RVR performance.

## Primary endpoint and reporting

Primary comparison: **test-set M=3**, deduplicated answer-first minus native answer-first in macro answer-group recall. The target is at least **2 percentage points** gain and no decrease in full-answer-group coverage rate. Report target failure if either condition fails. Do not change the budget/endpoint after observing results.

For every split/method/M report macro answer-group recall, full answer-group coverage rate, groups covered, occupied slots, distinct IDs, repeated slots and output token count under the fixed tokenizer. Show all four budgets and every method, including negative results. Full coverage means all gold groups, regardless of M; do not mislabel a thresholded MRecall@M as complete coverage. Also report available-pool coverage so missing answers outside the pool are visible.

Use paired query-level bootstrap confidence intervals (10,000 resamples, fixed seed 20261130, sorted percentile indices 249 and 9749) for the primary recall difference and descriptive paired differences against the strong greedy control. Queries are the resampling unit; document/alias rows are not independent samples. These intervals describe this fixed dataset and do not establish new-domain performance or causality for later retrieval.

Keep raw query-level rows, exact selected IDs (including duplicates), match-matrix identity, per-step traces, input/output hashes, exclusions and first outputs. No rerunning to select a better outcome. Record timings as descriptive shared-machine CPU observations, not a comparison with the paper's GPU efficiency.

## Independent checks and reproduction

Before evaluation, meaningful fixtures cover Unicode/alias boundaries, repeated document slots, tied scores, no matching passages, multi-answer passages, exhausted groups and non-oracle label isolation. Validate native selected-function equivalence privately with hashes of exact pinned source and retained input/output identities. A separately written checker must reconstruct token matching, selections, metrics, bootstrap target arithmetic and all cohort counts without importing the producer. A fresh execution compares scientific rows while preserving the first results.

The public repository contains independently written code, protocols and derived records, not the unlicensed RVR source or the passage corpus. Record QAMPARI/Wikipedia provenance and public-output boundaries. The website uses validated records only, labels saved/hypothetical interactions, makes oracle access explicit, and provides concise question/finding/example first with deeper details disclosed on demand. Native responsiveness, accessibility checks, failure/storage/motion/source utility, screenshots, performance, exact publication verification and a private owner-reviewed email remain separate delivery gates.

## Pre-seal schema correction

The first schema-only development preflight stopped at a missing exact alias-map key (`2018 Birmingham Classic - doubles`). No selection, coverage score or endpoint had been computed. The deterministic exact/unique-normalized/canonical-only adapter above was specified before the experimental seal; its provenance is retained for every group. This is a dataset-adaptation boundary, not an observed improvement. Native source checks use its supported answer_list format populated from these same fixed groups.

The next preflight also stopped on a publisher group containing only an empty string (`1251__wikitables_composition__dev`). Before scoring or freezing, the protocol was clarified to remove only wholly empty groups, retain their original records and counts, keep every query with any valid group, and fail on an empty query. This changes the annotation denominator from an unanswerable empty-string item and is reported as a data-adaptation limitation. No query is silently dropped.

A subsequent schema-only preflight rejected the initially expected 1,000-per-split count. The checked BM25 files actually contain 990 development and 983 test rows, each with 200 contexts. The study therefore fixes these complete released members (no query removed), truncating each pool to its first 100 candidates. The original RVR ground-truth release has 1,000 rows and is not used to inject missing queries or passages. Five development and six test groups are wholly empty and removed with provenance. The original count failure is retained, and no policy/coverage outcome had been scored.

Native selected-function parity covers M=3 on every natural query, plus all budgets on authored fixtures. Token-matching equivalence is checked on the actual query/candidate pairs. This is not an execution of the full GPU/LLM pipeline.
