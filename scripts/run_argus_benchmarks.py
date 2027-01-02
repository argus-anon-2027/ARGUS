"""Execute ARGUS IntegrityTrap-60 deterministic ECAC-5 evaluation and inspect HiddenDiscovery-12 ledgers."""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from argus.benchmarks import build_integrity_trap_60
from argus.benchmarks.suite_argus import evaluate_deterministic_ecac5_package

ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "results" / "benchmarks"


def compute_macro_f1(evals: list[dict]) -> dict[str, float]:
    tp = sum(1 for e in evals if e["ground_truth_corrupted"] and e["predicted_flagged"])
    tn = sum(1 for e in evals if not e["ground_truth_corrupted"] and not e["predicted_flagged"])
    fp = sum(1 for e in evals if not e["ground_truth_corrupted"] and e["predicted_flagged"])
    fn = sum(1 for e in evals if e["ground_truth_corrupted"] and not e["predicted_flagged"])
    f1_pos = (2 * tp / (2 * tp + fp + fn)) if (2 * tp + fp + fn) else 0.0
    f1_neg = (2 * tn / (2 * tn + fn + fp)) if (2 * tn + fn + fp) else 0.0
    return {
        "accuracy_pct": round(100.0 * (tp + tn) / len(evals), 2),
        "precision_pct": round(100.0 * tp / max(1, tp + fp), 2),
        "recall_pct": round(100.0 * tp / max(1, tp + fn), 2),
        "clean_fpr_pct": round(100.0 * fp / max(1, tn + fp), 2),
        "defect_f1": round(100.0 * f1_pos, 2),
        "macro_f1": round(50.0 * (f1_pos + f1_neg), 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Run ARGUS IntegrityTrap-60 ECAC-5 forensic benchmark.")
    ap.add_argument("--layer-ablation", action="store_true", help="Run cumulative ECAC-5 layer ablation on CPU.")
    args = ap.parse_args()

    pkgs = build_integrity_trap_60()
    with tempfile.TemporaryDirectory(prefix="argus-bench-") as tmp:
        td = Path(tmp)
        full_res = compute_macro_f1([evaluate_deterministic_ecac5_package(p, td / "full") for p in pkgs])
        out = {"IntegrityTrap_60_ECAC5": full_res}
        if args.layer_ablation:
            l12 = compute_macro_f1(
                [evaluate_deterministic_ecac5_package(p, td / "l12", enable_layer3_numeric=False, enable_layer4_citation=False, enable_claim_tag_lineage=False) for p in pkgs]
            )
            l13 = compute_macro_f1(
                [evaluate_deterministic_ecac5_package(p, td / "l13", enable_layer3_numeric=True, enable_layer4_citation=False, enable_claim_tag_lineage=False) for p in pkgs]
            )
            out["cumulative_ablation"] = {"L1_L2": l12, "L1_L3": l13, "L1_L4": full_res}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
