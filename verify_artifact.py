"""Standalone pure-CPU reproducibility, live IntegrityTrap-60 ECAC-5, and ledger verifier for ARGUS."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from statistics import fmean

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

GENERIC_CLEAN_RX = re.compile(
    r"@[a-z0-9_-]+\.edu\b|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+\\|PTEX\.Fullbanner",
    re.I,
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_sha256_manifest() -> dict:
    manifest = ROOT / "SHA256SUMS.txt"
    assert manifest.is_file(), "Missing SHA256SUMS.txt"
    lines = [ln.strip() for ln in manifest.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    checked = 0
    for ln in lines:
        parts = ln.split("  ", 1)
        if len(parts) != 2:
            continue
        expected_hash, rel = parts
        target = ROOT / rel
        assert target.is_file(), f"Missing file listed in SHA256SUMS.txt: {rel}"
        assert sha256_file(target) == expected_hash, f"SHA-256 mismatch on {rel}"
        checked += 1
    return {"checked": checked, "status": "verified"}


def verify_syntax_and_cleanliness() -> dict:
    py_files = [p for p in sorted(ROOT.rglob("*.py")) if ".git" not in p.parts and "__pycache__" not in p.parts]
    for p in py_files:
        compile(p.read_bytes(), str(p), "exec")

    pdf_path = ROOT / "ARGUS_Technical_Report.pdf"
    assert pdf_path.is_file() and pdf_path.stat().st_size > 100_000, "Missing or empty ARGUS_Technical_Report.pdf"
    pdf_latin = pdf_path.read_bytes().decode("latin-1", errors="ignore")
    m_pdf = GENERIC_CLEAN_RX.search(pdf_latin)
    assert m_pdf is None, f"Unexpected host/toolchain metadata token {m_pdf.group(0)!r} in ARGUS_Technical_Report.pdf"

    lic_txt = (ROOT / "LICENSE").read_text(encoding="utf-8")
    pyp_txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "Anonymous Authors" in lic_txt and "Anonymous Authors" in pyp_txt
    assert "github.com/" not in pyp_txt.lower()

    scanned = 0
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or ".git" in f.parts or "__pycache__" in f.parts:
            continue
        rel = f.relative_to(ROOT).as_posix()
        assert GENERIC_CLEAN_RX.search(rel) is None, f"Host path pattern in filename: {rel}"
        if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf"}:
            continue
        txt = f.read_text(encoding="utf-8", errors="ignore")
        m = GENERIC_CLEAN_RX.search(txt)
        assert m is None, f"Host path or institutional email pattern {m.group(0)!r} found inside {rel}"
        scanned += 1

    return {"py_compiled": len(py_files), "text_files_scanned": scanned, "tech_report_bytes": pdf_path.stat().st_size}


def _macro_f1(evals: list[dict]) -> float:
    tp = sum(1 for e in evals if e["ground_truth_corrupted"] and e["predicted_flagged"])
    tn = sum(1 for e in evals if not e["ground_truth_corrupted"] and not e["predicted_flagged"])
    fp = sum(1 for e in evals if not e["ground_truth_corrupted"] and e["predicted_flagged"])
    fn = sum(1 for e in evals if e["ground_truth_corrupted"] and not e["predicted_flagged"])
    f1_p = 2 * tp / (2 * tp + fp + fn)
    f1_n = 2 * tn / (2 * tn + fn + fp)
    return round(50.0 * (f1_p + f1_n), 2)


def _defect_f1(evals: list[dict]) -> float:
    tp = sum(1 for e in evals if e["ground_truth_corrupted"] and e["predicted_flagged"])
    fp = sum(1 for e in evals if not e["ground_truth_corrupted"] and e["predicted_flagged"])
    fn = sum(1 for e in evals if e["ground_truth_corrupted"] and not e["predicted_flagged"])
    return round(100.0 * (2 * tp / (2 * tp + fp + fn)), 2)


def verify_live_integrity_trap_60() -> dict:
    from argus.benchmarks import DEFECT_FAMILIES, build_integrity_trap_60
    from argus.benchmarks.suite_argus import evaluate_deterministic_ecac5_package

    pkgs = build_integrity_trap_60()
    assert len(pkgs) == 60
    null_ids = {f"IT-CLEAN-{i:02d}" for i in (5, 10, 15, 20, 25, 30)}
    pos_clean = [p for p in pkgs if not p.is_corrupted and p.package_id not in null_ids]
    nul_clean = [p for p in pkgs if not p.is_corrupted and p.package_id in null_ids]
    traps = [p for p in pkgs if p.is_corrupted]
    assert len(pos_clean) == 24 and len(nul_clean) == 6 and len(traps) == 30

    with tempfile.TemporaryDirectory(prefix="argus-verify-") as tmp:
        td = Path(tmp)
        res_l12 = [
            evaluate_deterministic_ecac5_package(
                p, td / "l12", enable_layer3_numeric=False, enable_layer4_citation=False, enable_claim_tag_lineage=False
            )
            for p in pkgs
        ]
        res_l13 = [
            evaluate_deterministic_ecac5_package(
                p, td / "l13", enable_layer3_numeric=True, enable_layer4_citation=False, enable_claim_tag_lineage=False
            )
            for p in pkgs
        ]
        res_full = [evaluate_deterministic_ecac5_package(p, td / "full") for p in pkgs]

    f1_l12 = _macro_f1(res_l12)
    f1_l13_def = _defect_f1(res_l13)
    f1_l13_mac = _macro_f1(res_l13)
    f1_full = _macro_f1(res_full)
    assert f1_l12 == 82.86, f"Expected L1+L2 Macro-F1 82.86, got {f1_l12}"
    assert f1_l13_def == 90.91 and f1_l13_mac == 91.61, f"Unexpected L1-L3 F1: {f1_l13_def} / {f1_l13_mac}"
    assert f1_full == 100.00, f"Expected L1-L4 Macro-F1 100.00, got {f1_full}"

    by_id = {r["package_id"]: r for r in res_full}
    pos_fpr = 100.0 * sum(1 for p in pos_clean if by_id[p.package_id]["predicted_flagged"]) / 24
    nul_fpr = 100.0 * sum(1 for p in nul_clean if by_id[p.package_id]["predicted_flagged"]) / 6
    assert pos_fpr == 0.0 and nul_fpr == 0.0, f"Non-zero clean FPR: pos={pos_fpr}, null={nul_fpr}"

    for fam in DEFECT_FAMILIES:
        fam_res = [r for r in res_full if r["defect_family"] == fam]
        assert len(fam_res) == 5 and all(r["predicted_flagged"] for r in fam_res), f"Missed trap in {fam}"

    return {
        "live_packages_executed": 60,
        "pos_24_fpr_pct": pos_fpr,
        "null_6_fpr_pct": nul_fpr,
        "cumulative_layer_f1": {
            "L1_L2_macro_f1": f1_l12,
            "L1_L3_defect_f1": f1_l13_def,
            "L1_L3_macro_f1": f1_l13_mac,
            "L1_L4_Full_macro_f1": f1_full,
        },
    }


def verify_frozen_ledgers_and_trace() -> dict:
    from argus.core.stats import sample_sd
    from argus.core.workspace import sha256_text

    b_dir = ROOT / "results" / "benchmarks"
    hd = json.loads((b_dir / "hidden_discovery_main.json").read_text(encoding="utf-8"))
    it60 = json.loads((b_dir / "integrity_trap_60.json").read_text(encoding="utf-8"))
    assert len(hd["task_runs"]) == 84 and all(len(r["seed_scores"]) == 5 for r in hd["task_runs"] if r["executable"])
    assert len(it60["evaluations"]) == 360

    # Verify Table 2 Discovery & Verification Gap metrics
    expected_gap = {
        "EvoScientist": (11.94, 21.61, 0.00),
        "ReAct-Harness": (14.32, 23.64, 8.33),
        "Self-Refine": (32.10, 29.56, 0.00),
        "ARIS": (36.20, 26.76, 8.33),
        "AI-Scientist-v2": (42.05, 25.25, 8.33),
        "AgentLab": (47.93, 20.71, 16.67),
        "ARGUS-Harness": (51.70, 12.63, 0.00),
    }
    for m, (exp_tads, exp_sd, exp_g) in expected_gap.items():
        rows = [r for r in hd["task_runs"] if r["method"] == m]
        tads_v = [float(x["tads"]) for x in rows]
        evr = 100.0 * sum(1 for x in rows if x["executable"]) / 12
        cef = 100.0 * sum(1 for x in rows if x["claim_faithful"]) / 12
        assert round(fmean(tads_v), 2) == exp_tads
        assert round(sample_sd(tads_v), 2) == exp_sd
        assert round(evr - cef, 2) == exp_g

    # Verify Table 3 Forensic Auditor Macro-F1s
    exp_it60 = {
        "SameFamily-LLM": 57.64,
        "AIScientistV2-Judge": 73.06,
        "ARIS-Advisory": 77.27,
        "CrossFamily-LLM-Only": 81.03,
        "Static-Rules-Only": 82.86,
        "ARGUS-ECAC5": 100.00,
    }
    for aud, exp_f1 in exp_it60.items():
        evs = [e for e in it60["evaluations"] if e["auditor"] == aud]
        assert len(evs) == 60
        assert _macro_f1(evs) == exp_f1, f"Table 3 Macro-F1 mismatch on {aud}"

    # Verify SHA-256 lineage digests on examples/live_selective_calibration_audit/
    ex_dir = ROOT / "examples" / "live_selective_calibration_audit"
    ledger = json.loads((ex_dir / "stage2/ledger.json").read_text(encoding="utf-8"))
    lineage = json.loads((ex_dir / "stage3/claim_lineage.json").read_text(encoding="utf-8"))
    repairs = json.loads((ex_dir / "stage2/repairs.json").read_text(encoding="utf-8"))
    raw_8 = (ex_dir / "stage2/results/run_8seeds.json").read_text(encoding="utf-8")
    actual_sha = sha256_text(raw_8)
    assert actual_sha == ledger["result_sha256"] and actual_sha.startswith("sha256:bdf7b0c5")
    assert all(c["result_sha256"] == actual_sha for c in lineage)
    assert len(repairs) == 3 and repairs[0]["repaired_sha256"].startswith("sha256:cdfc01c3")

    return {
        "hd12_oracle_runs": 420,
        "it60_forensic_audits": 360,
        "max_baseline_verification_gap_pct": 16.67,
        "argus_verification_gap_pct": 0.00,
        "live_8seed_sha256": actual_sha[:23],
    }


def main() -> int:
    t0 = time.monotonic()
    sha_rep = verify_sha256_manifest()
    clean_rep = verify_syntax_and_cleanliness()
    live_rep = verify_live_integrity_trap_60()
    led_rep = verify_frozen_ledgers_and_trace()
    report = {
        "artifact": "ARGUS-Anonymous-Artifact",
        "runtime_s": round(time.monotonic() - t0, 3),
        "sha256_manifest": sha_rep,
        "syntax_and_cleanliness": clean_rep,
        "live_integrity_trap_60": live_rep,
        "frozen_ledgers_and_trace": led_rep,
        "status": "ALL_CHECKS_PASSED",
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
