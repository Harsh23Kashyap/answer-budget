# Answer Budget

Deduplicating the optional answer-first passage bundle improves held-out answer-group recall by 1.55 percentage points at three slots (paired 95% bootstrap interval 1.24–1.89 points). This **misses the predeclared 2-point target**. It remains 5.13 points below the stronger marginal-coverage oracle.

This is a context-packing study inspired by RVR, not a reproduction of its trained retriever, verifier or full multi-round pipeline. The extension skips duplicate passage IDs and continues through answer groups. It is an annotation-assisted diagnostic, not a new annotation-free retrieval method.

All 990 released development questions and 983 test questions were retained. Each used the first 100 released BM25 candidates, seven packing policies and budgets 1, 3, 6 and 12, yielding 55,244 comparisons. Before scoring, eleven wholly empty answer groups were removed. Alias-map normalization and canonical fallbacks are recorded in DATA_ADAPTATION.md.

The independent validator reconstructed all selections, coverage, metrics and bootstrap intervals. The pinned author selection helper matched all 1,973 three-slot selections; 2,509,300 candidate-group matches were checked. A fresh execution reproduced every scientific record, excluding only timestamps and elapsed time. First outputs remain unchanged.

The browser inspector compares saved bundles, explains duplicate slots, exposes all policies and budgets, and exports a manifest bound to the validated study and exact input cache. `scripts/export_context.py` checks the manifest and builds an actual RVR-format context input locally. This formatting path is tested; no downstream retrieval or QA improvement has been measured.

Automatic alias matching can miss semantic support or count ambiguous mentions. Passage budgets are not token budgets. The three annotation-free diversity controls do not beat publisher rank here. Gold-label policies require the answer annotations. The interface's opening case is a post-run illustration selected among duplicate-slot cases with a deduplication gain; cohort results always include all 983 test questions.

The inspector, manifest consumer and full data projection are implemented. Native browser checks cover policy comparison, search, manual limits, error recovery, editing restoration and enlarged layouts. Dated laboratory measurements and delivery receipts remain separate from the scientific result; see QUALITY.md. These checks do not certify accessibility or establish human usefulness.
