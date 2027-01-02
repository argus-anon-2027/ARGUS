"""Generate ARGUS verification-gap and IntegrityTrap-60 forensic figures from frozen ledgers."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "results" / "benchmarks"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "figures"))
    args = ap.parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    hd = json.loads((BENCH_DIR / "hidden_discovery_main.json").read_text(encoding="utf-8"))
    it60 = json.loads((BENCH_DIR / "integrity_trap_60.json").read_text(encoding="utf-8"))

    methods = ["EvoScientist", "ReAct-Harness", "Self-Refine", "ARIS", "AI-Scientist-v2", "AgentLab", "ARGUS-Harness"]
    auds = ["SameFamily-LLM", "AIScientistV2-Judge", "ARIS-Advisory", "CrossFamily-LLM-Only", "Static-Rules-Only", "ARGUS-ECAC5"]

    fig, axes = plt.subplots(1, 2, figsize=(8.2, 2.95))
    evr, cef = [], []
    for m in methods:
        runs = [r for r in hd["task_runs"] if r["method"] == m]
        evr.append(100.0 * sum(1 for r in runs if r["executable"]) / len(runs))
        cef.append(100.0 * sum(1 for r in runs if r["claim_faithful"]) / len(runs))
    axes[0].plot(range(len(methods)), evr, marker="o", color="#0D9488", label="EVR (%)")
    axes[0].plot(range(len(methods)), cef, marker="s", color="#1D4ED8", label="CEF (%)")
    axes[0].set_xticks(range(len(methods)), methods, rotation=24, ha="right", fontsize=7.5)
    axes[0].set_title("(a) Execution-to-Claim Verification Gap")
    axes[0].legend(loc="upper left", fontsize=7.0)

    f1s = [it60["summary"][a]["macro_f1"] for a in auds]
    axes[1].bar(range(len(auds)), f1s, color=["#94A3B8", "#F59E0B", "#E05A47", "#0EA5E9", "#14B8A6", "#1D4ED8"])
    axes[1].set_xticks(range(len(auds)), auds, rotation=24, ha="right", fontsize=7.5)
    axes[1].set_title("(b) IntegrityTrap-60 Macro-F1")
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_argus_teaser.png", dpi=300, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)
    print(f"Generated ARGUS figures in {out_dir}")


if __name__ == "__main__":
    main()
