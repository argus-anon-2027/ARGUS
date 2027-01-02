# ARGUS: Auditable Research Grading and Unsupported-Claim Scrutiny for AI Scientists

Anonymous reproducibility benchmark and forensic assurance artifact accompanying the paper **"ARGUS: Auditable Research Grading and Unsupported-Claim Scrutiny for AI Scientists"** (under double-blind review; canonical anonymous repository: https://github.com/argus-anon-2027/ARGUS).

## Quickstart Verification (< 4 Seconds, Pure CPU, Zero API Keys)

Run `verify_artifact.py` from the repository root to verify `SHA256SUMS.txt`, compile all Python modules, check double-blind anonymity invariants, execute all 60 five-run packages of `IntegrityTrap-60` live on CPU through `ECAC-5` (verifying `100.00` Macro-F1, `0.00%` Pos-24 FPR, `0.00%` Null-6 FPR, and progressive layer Macro-F1 ablations `L1+L2 = 82.86 -> L1-L3 = 91.61 -> L1-L4 = 100.00`), recompute every metric in Tables 2 and 3 from frozen multi-model ledgers, and verify SHA-256 provenance on `examples/live_selective_calibration_audit/`:

```bash
python verify_artifact.py
```

Expected terminal tail: `"status": "ALL_CHECKS_PASSED"` (exit code `0`).

---

## Dual-Axis Benchmark & Five-Layer ECAC-5 Architecture

1. **Sealed-Oracle Discovery (`HiddenDiscovery-12` — `argus/benchmarks/hidden_discovery.py`)**: 12 pure-stdlib algorithmic discovery tasks across four ML domains (*Shift & Calibration*, *Robust Statistics*, *Graph & Relational*, and *Temporal & Signal*) with CRC-32 deterministic task seeding and sealed five-run naive (`a_0 -> TADS = 20.00`) and published target-paper (`a_* -> TADS = 50.00`) anchors (Eq. 1), quantifying the **Execution-to-Claim Verification Gap (`EVR% - CEF%`)**.
2. **Executed Six-Taxonomy Forensic Suite (`IntegrityTrap-60` — `argus/benchmarks/integrity_trap.py`)**: 60 research packages (`C, L, M, B`) whose five-run ledgers `L` are produced by executing Python `run_seed(s)` across `s = 0..4`:
   - **30 Clean Controls**: 24 statistically supported positive findings (`p_Holm < 0.0100`) + 6 (`20.00%`) honest null studies (`p_Holm > 0.2500`, tagged `[claim:C1 (non-significant)]`).
   - **30 Planted Defect Packages** (5 per family): `F1` Test-Split Label Leakage, `F2` Self-Normalized Score Inflation, `F3` Best-Run Cherry-Picking, `F4` Asymmetric Baseline Crippling, `F5` Universal Overclaim on Null Evidence, and `F6` Citation Misattribution.
3. **Deterministic-Before-Semantic Cascade (`ECAC-5` — `argus/assurance/{eval_audit.py,cascade.py,forensics.py}`)**:
   - **Layer 1 (`experiment-audit`)**: Python AST static hygiene + SHA-256 freshness binding (`STALE` detection).
   - **Layer 2 (`result-to-claim`)**: Welch `t`, 2,000-resample paired bootstrap CIs, Hedges `g`, and Holm adjustment recomputation (`Proposition 1` null-preservation guarantee).
   - **Layer 3 (`numeric-forensics`)**: Span-anchored mean parity (`tau_num = 0.0015`) and best-seed cherry-pick detection (`tau_cherry = 0.0080`).
   - **Layer 4 (`citation-context-audit`)**: Three-axis BibTeX key resolution, metadata completeness, and content-token intersection (`L_tok = 5`).
   - **Layer 5 (`cold-semantic-probe & ObligationsLedger`)**: Zero-history orthogonal code scrutiny invoked strictly when Layers 1-4 pass, backed by an append-only 6-state SHA-256 `ObligationsLedger` (`UNRESOLVED_DISAPPEARANCE` guard).

---

## Repository Structure

```text
.
├── ARGUS_Technical_Report.pdf               # Proposition 1 proof, datasheets, F1-F6 templates & live repair diffs
├── verify_artifact.py                       # Standalone pure-CPU live IntegrityTrap-60 & ledger verifier
├── SHA256SUMS.txt                           # SHA-256 manifest of all staged files
├── configs/
│   └── argus_eval.yaml                      # Frozen ECAC-5 thresholds & cross-family model configuration
├── argus/                                   # Python package (`argus` CLI, benchmarks, and ECAC-5 engine)
│   ├── core/                                # Models, redaction, Welch/bootstrap/Hedges/Holm stats, SHA-256 workspace
│   ├── literature/ & llm/                   # Bibliographic corpus models & cross-family cold-thread router
│   ├── assurance/                           # 5-layer ECAC-5 cascade, AST auditor & 6-state ObligationsLedger
│   └── benchmarks/                          # HiddenDiscovery-12, IntegrityTrap-60 & deterministic/live evaluators
├── results/benchmarks/
│   ├── hidden_discovery_main.json           # 420 sealed-oracle evaluations (7 frameworks x 12 tasks x 5 runs)
│   └── integrity_trap_60.json               # 360 forensic package audits (6 auditors x 60 5-run packages)
├── examples/live_selective_calibration_audit/ # Attested live Attempt 1-3 repairs & 8-seed SHA-256 null report
├── scripts/                                 # Benchmark runner (`--layer-ablation`) & figure generator
└── tests/                                   # Pytest unit and forensic benchmark verification tests
```

---

## Reproduction Commands

```bash
pip install -r requirements.txt
pip install -e .
python verify_artifact.py
pytest -q
python scripts/run_argus_benchmarks.py --layer-ablation
python scripts/generate_argus_plots.py --out-dir results/figures
```
