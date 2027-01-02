"""Typer CLI (`argus`) for HiddenDiscovery-12, IntegrityTrap-60, and ECAC-5 forensic verification."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

import typer
from rich.console import Console

from . import __version__
from .benchmarks import build_integrity_trap_60, list_hidden_discovery_tasks
from .benchmarks.suite_argus import evaluate_deterministic_ecac5_package
from .config import Settings
from .core.workspace import sha256_text

app = typer.Typer(
    name="argus",
    help="ARGUS — Auditable Research Grading and Unsupported-Claim Scrutiny for AI Scientists.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


@app.command()
def version() -> None:
    """Print the ARGUS version."""
    console.print(__version__)


@app.command()
def status(as_json: bool = typer.Option(False, "--json", help="Emit JSON status")) -> None:
    """Inspect configured cross-family models and Reviewer Independence status."""
    cfg = Settings.from_env()
    payload = {"version": __version__, **cfg.public_status()}
    if as_json:
        console.print_json(json.dumps(payload))
    else:
        console.print(f"ARGUS v{__version__} | cross_family_ok={payload['reviewer_independence']['cross_family_ok']}")


@app.command()
def benchmark(as_json: bool = typer.Option(False, "--json", help="Emit JSON inventory")) -> None:
    """Inspect HiddenDiscovery-12 tasks and execute live deterministic ECAC-5 audit on IntegrityTrap-60."""
    tasks = list_hidden_discovery_tasks()
    pkgs = build_integrity_trap_60()
    with tempfile.TemporaryDirectory(prefix="argus-cli-") as tmp:
        evals = [evaluate_deterministic_ecac5_package(p, Path(tmp)) for p in pkgs]
    acc = round(100.0 * sum(1 for e in evals if e["correct"]) / len(evals), 2)
    payload = {
        "hidden_discovery_12_tasks": len(tasks),
        "integrity_trap_60_packages": len(pkgs),
        "ecac5_deterministic_accuracy_pct": acc,
    }
    if as_json:
        console.print_json(json.dumps(payload))
    else:
        console.print(
            f"ARGUS Suites: HiddenDiscovery-12 ({len(tasks)} tasks) | "
            f"IntegrityTrap-60 ({len(pkgs)} packages, ECAC-5 accuracy={acc:.2f}%)"
        )


@app.command("verify-trace")
def verify_trace(trace_dir: Path = typer.Argument(..., exists=True)) -> None:
    """Verify SHA-256 lineage binding on an attested live research audit directory."""
    ledger = json.loads((trace_dir / "stage2/ledger.json").read_text(encoding="utf-8"))
    raw_txt = (trace_dir / "stage2/results/run_8seeds.json").read_text(encoding="utf-8")
    actual = sha256_text(raw_txt)
    assert actual == ledger["result_sha256"], f"Digest mismatch: {actual} != {ledger['result_sha256']}"
    console.print(f"Verified SHA-256 lineage digest: {actual}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
