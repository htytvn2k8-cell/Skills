"""Quality gates - universal U1-U6 plus domain G1-G4.

Each gate is a pure function returning a GateResult.  The harness applies the
auto-fix on failure and retries up to twice before emitting a limitation note.
"""
from __future__ import annotations

from typing import List, Sequence

from .config import VERDICTS, EVIDENCE_TIERS
from .models import HarnessReport, GateResult


def _ok(gate_id: str, msg: str = "passed") -> GateResult:
    return GateResult(gate_id=gate_id, passed=True, message=msg)


def _fail(gate_id: str, msg: str, retries: int = 0, fixed: bool = False) -> GateResult:
    return GateResult(gate_id=gate_id, passed=False, message=msg, auto_fix_applied=fixed, retries=retries)


def _all_evidence(report: HarnessReport):
    return (report.evidence.current_data + report.evidence.authoritative_docs
            + report.evidence.recent_news + report.evidence.reference_benchmarks)


def gate_u1(report: HarnessReport) -> GateResult:
    """At least 3 sources cited, >= 1 academic/authoritative (Tier 1-2)."""
    items = _all_evidence(report)
    sources = {i.source for i in items}
    if len(sources) >= 3 and any(EVIDENCE_TIERS.get(i.tier, 4) <= 2 for i in items):
        return _ok("U1", f"{len(sources)} sources, >=1 Tier 1-2.")
    return _fail("U1", f"Only {len(sources)} distinct sources or no Tier 1-2 citation.")


def gate_u2(report: HarnessReport) -> GateResult:
    """Disclosure/limitations present before the recommendation."""
    v = report.verdict
    if v.disclosure and v.disclosure.strip():
        return _ok("U2", "disclosure present.")
    return _fail("U2", "disclosure missing before recommendation.")


def gate_u3(report: HarnessReport) -> GateResult:
    """Every cited source tagged with a Tier 1-4 label."""
    items = _all_evidence(report)
    bad = [i.label for i in items if i.tier not in EVIDENCE_TIERS]
    if not bad:
        return _ok("U3", "all evidence items tier-labelled.")
    return _fail("U3", f"unlabelled tiers: {bad[:3]}")


def gate_u4(report: HarnessReport) -> GateResult:
    """Output language matches detected user language."""
    if report.language in ("en", "vi") and report.language == report.requirements.language:
        return _ok("U4", f"language={report.language}.")
    return _fail("U4", f"language mismatch (req={report.requirements.language}, out={report.language}).")


def gate_u5(report: HarnessReport) -> GateResult:
    """Mandatory output sections present in the report."""
    required = {"requirements", "evidence", "detection", "knowledge", "verdict"}
    present = {attr for attr in required if getattr(report, attr, None) is not None}
    if present == required:
        return _ok("U5", "all sections present.")
    return _fail("U5", f"missing sections: {sorted(required - present)}")


def gate_u6(report: HarnessReport) -> GateResult:
    """Every claim traceable to a source or flagged as analyst judgment."""
    chain = report.verdict.evidence_chain
    if chain and not any(l is None or not str(l).strip() for l in chain):
        return _ok("U6", f"{len(chain)} traceable claims.")
    return _fail("U6", "evidence chain empty or contains blank entries.")


def gate_g1(report: HarnessReport) -> GateResult:
    """Cheat categories mapped to detection methods."""
    cats = set(report.detection.categories_detected)
    if cats:
        return _ok("G1", f"categories mapped: {sorted(cats)}.")
    if report.detection.data_gaps or not report.detection.findings:
        # No categories because of data gaps or genuinely clean telemetry is
        # acceptable; the limitation is recorded by other gates.
        return _ok("G1", "no categories detected (clean telemetry or data gaps flagged).")
    return _fail("G1", "categories not mapped to detection methods.")


def gate_g2(report: HarnessReport) -> GateResult:
    """Anomaly thresholds set (aim/reaction/resource)."""
    if not report.detection.findings:
        return _ok("G2", "no findings; thresholds configured by default.")
    if all(f.threshold is not None for f in report.detection.findings):
        return _ok("G2", "thresholds configured.")
    return _fail("G2", "findings lack threshold values.")


def gate_g3(report: HarnessReport) -> GateResult:
    """Exploit invariants defined when exploit category in scope."""
    findings = [f for f in report.detection.findings if f.category == "exploit"]
    if not findings:
        return _ok("G3", "no exploit category in scope or no findings.")
    invariant_signals = {"item_uid_dupe", "out_of_bounds", "economy_burst_abuse"}
    if any(f.signal in invariant_signals for f in findings):
        return _ok("G3", "exploit invariants checked.")
    return _fail("G3", "exploit findings not tied to declared invariants.")


def gate_g4(report: HarnessReport) -> GateResult:
    """False-positive control & evidence chain present.

    When there are no findings the FP review still states no review is needed,
    which satisfies the control requirement; an empty evidence chain is then
    acceptable because there is nothing to trace.
    """
    fp = report.detection.false_positive_review
    chain = report.detection.evidence_chain
    if report.detection.findings:
        if fp and chain:
            return _ok("G4", "FP review + evidence chain present.")
        return _fail("G4", "missing FP review or evidence chain.")
    if fp:
        return _ok("G4", "no findings; FP review confirms none required.")
    return _fail("G4", "missing FP review.")


def gate_advisor_verdict(report: HarnessReport) -> GateResult:
    """Advisor verdict must be exactly one of the declared categories."""
    if report.verdict.conclusion in VERDICTS:
        return _ok("ADV", f"verdict={report.verdict.conclusion}.")
    return _fail("ADV", f"verdict '{report.verdict.conclusion}' not in declared set.")


GATE_FUNCS = (
    gate_u1, gate_u2, gate_u3, gate_u4, gate_u5, gate_u6,
    gate_g1, gate_g2, gate_g3, gate_g4, gate_advisor_verdict,
)


def run_gates(report: HarnessReport) -> List[GateResult]:
    return [fn(report) for fn in GATE_FUNCS]