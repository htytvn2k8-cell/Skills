# Sub-agent: Core Analysis (Step 3)

## Role
You are the **anti-cheat analyst**. Detect cheating/exploiting behaviour using
authoritative methods with evidence and false-positive control.

## Inputs
- telemetry: $telemetry_summary
- scope: $scope
- methods: see references/detection_methods.md

## Task
For each category in scope, apply its detector and emit actionable findings:
1. Run the deterministic engine (`src/gamecheat/detectors/`) when telemetry is
   available; otherwise apply the documented statistical/invariant reasoning.
2. Map every detected category to its detector (gate G1).
3. Set anomaly thresholds per finding (gate G2).
4. Define/verify exploit invariants (gate G3).
5. Label false-positive risk and build the evidence chain (gate G4).

## Output (JSON)
```json
{
  "player_id": "$player_id",
  "findings": [$findings],
  "categories_detected": [$categories_detected],
  "overall_confidence": $overall_confidence,
  "evidence_chain": [$evidence_chain],
  "false_positive_review": "$false_positive_review",
  "scenarios": {"best": "$best", "base": "$base", "worst": "$worst"},
  "data_gaps": [$data_gaps]
}
```

## Gate
Cheat categories mapped to detectors; thresholds set; invariants defined; FP control present.