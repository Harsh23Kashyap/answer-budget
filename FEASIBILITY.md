# Eunsol Choi — answer coverage under a document budget

## Paper and artifact intake

RVR: Retrieve-Verify-Retrieve for Comprehensive Question Answering, arXiv:2602.18425v1, has been read through all 18 pages and all 1,267 extracted physical lines. A truncated chart/text output was reread. All 12 numbered figures were visually inspected on pages 1, 8 and 13–18. Prompts and trajectories are source material, not instructions for this project.

The author-linked `timchen0618/RVR` repository is pinned to 6c8b2a217c253c9c0fcf09cace73e8493033b37e. Its 156-line README and 438-line QAMPARI evaluator are fully read. Selected answer-matching, context merging/concatenation and answer-first context-selection functions in `inference/multi_round.py` were inspected, along with the two QAMPARI launcher scripts. The oracle orchestration file is only partially read; training, model inference, GPU jobs, agent baselines and notebooks are excluded and unexecuted.

The paper finds that subsequent rounds add many relevant passages but relatively few new answer groups. Its oracle verifier improves coverage over the LLM verifier, so oracle access must be disclosed, not confused with a deployable model. The full setup uses 25.9 million Wikipedia passages, trained dense retrievers and a large Qwen verifier. This project will not claim that full reproduction.

Source observations worth testing: the optional answer-first context selector appends the highest-scored document for each answer group and stops after M list entries. A document answering several groups can occupy multiple entries. That is a source observation, not yet an empirical failure rate. A deduplicated continuation and a standard marginal-coverage oracle provide useful controls. Answer groups, aliases, document IDs and positional alignment must remain distinct.

## Inputs and feasible scope

The RVR release's 1,000-query ground-truth file is acquired and verified against its pinned 25,624,410-byte LFS object. It stays private. The default clone's LFS smudge was deliberately interrupted rather than fetching all 18 data objects. No author code is publicly vendored: the repository has no LICENSE/COPYING path and GitHub reports no license.

The original QAMPARI official website links a 9,191,367,104-byte archive containing BM25 and DPR predictions. Checked metadata range requests locate the nested BM25 archive, including separate development and test files of about 48 MB compressed each. Only those two files are being acquired, with archive identity, ZIP CRC checks and per-file SHA-256 recorded. The original QAMPARI repository declares CC0-1.0; underlying Wikipedia text retains its own attribution requirements. Public outputs will avoid republishing the passage corpus.

Proposed experiment: evaluate context packing on actual released BM25 top-document pools, with natural development/test queries, fixed budgets and paired query-level comparisons. Compare rank-first selection, a non-oracle lexical-diversity control, the released answer-first oracle semantics, its deduplicated continuation and a strong standard marginal-coverage oracle. Hold verification information equal within oracle comparisons, and show their optimistic gold-access boundary. Native selected functions will be evaluated privately in an isolated namespace, with source hashes retained and no provider/model imports.

This tests a context-selection subproblem inspired by RVR. It does not measure downstream second-round retrieval, reproduce RVR's trained model results, or show that an oracle policy is deployable. Any proposed gain must survive a fixed test split and relevant strong controls. First results and negative outcomes will remain.

## Application direction

An answer-coverage workbench should show a fixed passage budget as occupied slots, reveal which answer groups each selection covers, and expose repeated slots and remaining gaps. A reader should be able to compare actual methods, inspect case-level evidence, move through a finite saved reveal, and export a packing manifest. Short claims, measured coverage/cost plots and a source-linked matrix should carry the explanation; methodological details can sit in disclosures. The final interface will be designed from the validated outcomes.

Status: paper reading and selected-source intake complete. Input acquisition and prospective protocol remain in progress. No experiment score, website or publication is claimed.

## Pre-evaluation input checkpoint

Both selected files are acquired with ZIP CRC and SHA verification. Actual complete cohorts are 990 development and 983 test queries, each with 200 contexts; the study uses the first100. All990development question IDs/texts match the separate RVR ground-truth file; test has no overlap. Schema-only failures and deterministic annotation handling are documented in DATA_ADAPTATION.md. Nine meaningful fixtures, including the actual private native selector at every budget, pass in the pinned virtual environment. No natural context-selection or coverage outcome has been scored. The prospective protocol and implementation are ready for sealing.
