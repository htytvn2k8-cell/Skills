# Domain Glossary - Game Anti-Cheat & Exploit Detection

Canonical terminology used across the skill markdown, the agent prompts, and
the executable engine. Definitions are kept authoritative and concise; every
agent prompt may assume the terms below have their stated meaning.

## Cheating categories (taxonomy)

| Term | Definition | Engine detector |
|------|------------|----------------|
| **Aimbot** | An external aid that automatically aims (and often fires) at opponents, producing inhuman accuracy/reaction. | `AimbotDetector` |
| **Triggerbot** | A sub-variant of aimbot that auto-fires the instant the crosshair crosses a valid target. | `AimbotDetector` (reaction + snap signals) |
| **Wallhack / ESP** | Rendering or tracking of opponent positions through solid geometry (no line of sight). | `WallhackDetector` |
| **Macro / Scripted input** | Automated input fired on a near-perfect clock (low inter-arrival jitter). | `MacroDetector` |
| **Memory tamper** | Modification of process memory regions that violates a server-authoritative invariant (hash mismatch). | `MemoryIntegrityDetector` |
| **Exploit** | Abuse of a game-logic bug to gain advantage; invariants: item-uid dupe, out-of-bounds position, economy burst. | `ExploitDetector` |

## Methodology terms

| Term | Definition |
|------|------------|
| **Server-authoritative validation** | The server is the source of truth; client claims are validated against server state. |
| **Behavioural / statistical anomaly detection** | Flagging players whose telemetry deviates from a calibrated human distribution. |
| **Invariant** | A property that the game must always hold (e.g. item uids are unique, positions stay in bounds). A violated invariant = confirmed exploit. |
| **False-positive (FP) control** | Explicit risk labelling + human-review queue for high-FP signals before enforcement. |
| **Evidence chain** | A traceable, per-claim list linking each finding to the samples + thresholds that produced it. |
| **Confidence** | 0..1 score per finding; aggregated to an overall confidence that maps to a declared verdict. |

## Evidence hierarchy (tiers)

| Tier | Source class |
|------|--------------|
| **Tier 1** | Systematic review / meta-analysis / official standard |
| **Tier 2** | Peer-reviewed academic paper / RCT |
| **Tier 3** | Industry report / professional association guideline / vendor docs |
| **Tier 4** | News / blog / vendor marketing material |

## Verdict categories (advisor output)

The advisor must emit **exactly one** of:

1. **Confirmed Cheat/Exploit** - invariant violation or high-confidence behavioural corroboration.
2. **Suspicious (needs review)** - signal above medium confidence but below the confirmed threshold; route to human review.
3. **No Evidence** - detectors evaluated and found nothing actionable.
4. **Inconclusive** - required inputs missing/insufficient; cannot evaluate.

## Integrity principles

- **Disclosure before recommendation**: limitations and FP risk are stated before any verdict.
- **Never fabricate**: missing data is flagged, not invented.
- **Reproducibility**: the same telemetry + thresholds yield the same findings (deterministic engine).
- **Appeal path**: confirmed enforcement must preserve the full evidence chain for appeal.