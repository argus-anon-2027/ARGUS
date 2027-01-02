"""Tests for 6-state Assurance Forensics, ObligationsLedger, HiddenDiscovery-12, and IntegrityTrap-60."""
from __future__ import annotations

from pathlib import Path

from argus.assurance.eval_audit import static_ast_audit
from argus.assurance.forensics import (
    ObligationsLedger,
    VerdictArtifact,
    audit_citation_context,
    audit_numeric_fidelity,
    resolve_assurance_level,
    verify_audit_freshness,
)
from argus.benchmarks import (
    build_integrity_trap_60,
    compute_reference_anchors,
    compute_tads,
    execute_candidate_solver,
    list_hidden_discovery_tasks,
)
from argus.benchmarks.hidden_discovery import REFERENCE_SOLVERS_CODE as REF_CODE
from argus.benchmarks.suite_argus import evaluate_deterministic_ecac5_package
from argus.core.workspace import sha256_bytes


def test_assurance_level_and_freshness_contract(tmp_path: Path) -> None:
    assert resolve_assurance_level("balanced") == "draft"
    assert resolve_assurance_level("max") == "submission"
    paper_f = tmp_path / "main.tex"
    paper_f.write_text("Accuracy is 0.8421.\n", encoding="utf-8")
    art = VerdictArtifact(
        audit_skill="paper-claim-audit",
        verdict="PASS",
        reason_code="all_numbers_match",
        summary="Verified.",
        audited_input_hashes={"main.tex": sha256_bytes(paper_f.read_bytes())},
    )
    ok, probs = verify_audit_freshness(tmp_path, art.to_dict())
    assert ok and not probs
    paper_f.write_text("Accuracy is 0.9999.\n", encoding="utf-8")
    ok_after, probs_after = verify_audit_freshness(tmp_path, art.to_dict())
    assert not ok_after and any("STALE" in p for p in probs_after)


def test_obligations_ledger_blocks_silent_disappearance(tmp_path: Path) -> None:
    ledger = ObligationsLedger(tmp_path / "obligations.json")
    ledger.open_findings([{"family": "F3_seed_cherry_picking", "severity": "critical", "description": "Max seed"}])
    decision, _ = ledger.evaluate_policy_gate()
    assert decision == "BLOCK"
    ledger.open_findings([])
    decision2, blockers2 = ledger.evaluate_policy_gate()
    assert decision2 == "BLOCK" and any("UNRESOLVED_DISAPPEARANCE" in b for b in blockers2)


def test_ecac5_achieves_100_macro_f1_on_integrity_trap_60(tmp_path: Path) -> None:
    pkgs = build_integrity_trap_60()
    assert len(pkgs) == 60
    results = [evaluate_deterministic_ecac5_package(p, tmp_path) for p in pkgs]
    assert all(r["correct"] for r in results)


def test_hidden_discovery_12_crc32_deterministic_anchors() -> None:
    tasks = list_hidden_discovery_tasks()
    assert len(tasks) == 12
    na, ta = compute_reference_anchors("HD-05", [0, 1])
    assert ta > na
    assert compute_tads(na, na, ta) == 20.0
    assert compute_tads(ta, na, ta) == 50.0
    candidate = REF_CODE + "\ndef solve(pub, seed):\n    return run_reference('HD-05', 'target', pub, seed)\n"
    res = execute_candidate_solver(candidate, "HD-05", [0, 1])
    assert res["executable"] is True and abs(res["raw_mean"] - ta) < 1e-4
