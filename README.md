# Answer Budget

[Study website](https://harsh23kashyap.github.io/answer-budget/)

A document-budget inspector and reproducible context-packing study inspired by [RVR](https://arxiv.org/abs/2602.18425).

At three passage slots, continuing past duplicate IDs improves held-out answer-group recall by **1.55 percentage points** over the original answer-first bundle (95% paired bootstrap interval 1.24–1.89). It **misses the registered 2-point target**, and trails a stronger coverage oracle by 5.13 points. This is an annotation-assisted context-packing diagnostic, not a reproduction of RVR's trained retrieval pipeline or a new annotation-free retrieval algorithm.

## Inspect and apply

The site compares saved passage bundles across 1,973 QAMPARI questions, seven policies and four budgets. Its application is a local context-building desk: inspect duplicate slots, try a manual bundle, then download a manifest that binds the selection to the validated study and input cache. The exporter writes real RVR-format context input. No downstream retrieval or generation benefit has been measured.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock.txt
python scripts/fetch_inputs.py
python -m unittest discover -s tests -v
python scripts/check_preserved.py
python validate.py
python website/build.py
python website/check_projection.py
python3 -m http.server 4402 --directory dist
```

The fetcher checks the pinned archive member sizes, CRC32 and SHA-256 identities. It downloads only the released development/test BM25 pools and selected author source needed for private local validation. No train split, full Wikipedia corpus, GPU pipeline or provider client is run. The input caches and author source are excluded from the repository. Approximately 100 MB of input downloads are needed.

To consume a browser selection:

```sh
python scripts/export_context.py ~/Downloads/selection.json --out retriever-context.json
```

The CLI rejects forged study/input identities, unsupported budgets, out-of-pool IDs, hidden oracle access and changed preset selections. Manual previews are explicitly excluded from study totals. It writes the context input and a separate provenance receipt. No file is uploaded.

## Evidence

- `PROTOCOL.md`: frozen design and threshold, before natural outcomes.
- `DATA_ADAPTATION.md`: pre-scoring annotation repair rules and retained failures.
- `results/freeze.json`: hashes of all 18 registered scientific inputs.
- `results/study.json.gz`: retained first outputs, 55,244 comparisons.
- `results/validation.json` and `results/native-validation.json`: independent reconstruction and selected author-function parity.
- `results/reproduction.json`: fresh execution matches all scientific fields, excluding timestamp and elapsed time.
- `FINDINGS.md`: result and inference limits.

`python scripts/reproduce.py` performs a fresh producer run in a temporary directory and compares scientific records against the retained first result. It never replaces the original study. Local execution logs are kept under the ignored `analysis/` directory.

Automatic alias matches are proxies for support, not semantic evidence judgments. All 990 development and 983 test questions remain; eleven wholly empty answer groups were removed before scoring. Gold-access modes need answer annotations. Non-oracle diversity controls do not beat publisher rank. The opening case is a post-run illustration, not a representative sample.

## Sources and credits

[QAMPARI](https://samsam3232.github.io/qampari/) annotations are CC0; underlying Wikipedia content has its own attribution requirements. Passage text is kept in the local cache and is not bundled in the website. IDs, titles, annotations and derived coverage remain inspectable. The pinned [RVR repository](https://github.com/timchen0618/RVR/tree/6c8b2a217c253c9c0fcf09cace73e8493033b37e) has no discoverable license at that revision; its source is not vendored here.

Chivo and Newsreader are self-hosted under the SIL Open Font License; license and source files accompany them. Interface review uses the local UI guidance and Damir Sokolovsky's [Unslop](https://heydamir.design/unslop), CC BY 4.0, pinned at `620163eedb3529d9cd23a3994ed8d287d06f760d`. The editing utility is reused from this portfolio's Circuit Repair Desk.

The first published release passed cloud reconstruction of the retained study, all 13 tests and the browser projection checks. Native interaction, responsive and automated accessibility evidence is described in QUALITY.md. The first official PageSpeed report scored 100 mobile / 97 desktop performance; its desktop layout-shift finding led to a reserved, initially rendered opening bundle. That first report remains tied to its measured revision. No spoken screen-reader or user study is claimed.
