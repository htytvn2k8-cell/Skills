# Detection Methods - Game Anti-Cheat & Exploit Detection

Authoritative detection methods, their signals, formulas, calibrated
thresholds, and false-positive notes. These mirror the executable
implementation in `src/gamecheat/detectors/` and the calibration in
`src/gamecheat/config.py`. When the markdown skill or the agent harness reasons
about detection, it must use the methods below.

## 1. Aimbot detection (`AimbotDetector`)

### 1.1 Elevated headshot rate
- **Metric:** `headshot_rate = headshots / hits`
- **Thresholds (calibrated):**
  - flag: `>= 0.70`
  - critical: `>= 0.85`
- **Confidence:** sigmoid ramp between flag and critical.
- **FP note:** small hit counts inflate the rate; require `>= 50` shots for stable statistics.

### 1.2 Abnormal reaction time
- **Metrics:** `reaction_time_mean_ms`, `reaction_time_std_ms`
- **Thresholds:**
  - flag: `<= 160 ms`
  - critical: `<= 110 ms`
  - scripted signature: std `<= 15 ms` (too consistent)
- **Confidence:** max of mean-ramp and std-ramp.
- **FP note:** network latency can lower observed reaction time; corroborate with snap signal.

### 1.3 Single-frame snap
- **Metric:** `snap_count_critical` = rotations `>= 30 deg` in a single frame.
- **Threshold:** `>= max(5, 0.2 * shot_count)` critical snaps.
- **FP note:** legit flicks happen but rarely repeatedly; require multiple occurrences.

## 2. Wallhack / ESP detection (`WallhackDetector`)

### 2.1 Pre-aim through walls
- **Metric:** `pre_aim_ratio` = fraction of aim events that begin targeting an entity **before** line of sight.
- **Threshold:** flag `>= 0.30`; critical `>= 0.60`.
- **FP note:** audio cues and game sense can explain occasional pre-aim; require sustained ratio + duration.

### 2.2 Wall-tracking duration
- **Metric:** total `duration_ms` while `line_of_sight = False`.
- **Threshold:** flag `>= 1.5 s`; critical `>= 4.5 s`.

## 3. Macro / scripted input (`MacroDetector`)

### 3.1 Input cadence regularity
- **Metric:** `input_cadence_std_ms` over same-action inter-arrival deltas.
- **Threshold:** scripted `<= 6 ms` (humans have natural jitter).
- **Confidence:** ramp from flag (`~12 ms`) to critical.
- **FP note:** require `>= 40` inputs for stable cadence statistics.

## 4. Memory integrity (`MemoryIntegrityDetector`)

### 4.1 Hash mismatch
- **Metric:** `mismatch_count` of memory checkpoints where `expected_hash != actual_hash`.
- **Threshold:** `> 0` mismatches.
- **Confidence:** `1.0` (invariant; no soft ramp).
- **FP note:** false positives are extremely rare; a single mismatch is critical.

## 5. Exploit detection (`ExploitDetector`)

### 5.1 Item-uid dupe
- **Invariant:** an item uid appears at most once per snapshot.
- **Metric:** `duplicated_uid_count`.
- **Confidence:** `1.0` (invariant violation = confirmed exploit).

### 5.2 Out of bounds
- **Invariant:** all positions stay within `level_bounds`.
- **Metric:** `oob_sample_count` outside bounds.
- **Confidence:** `1.0`.

### 5.3 Economy burst abuse
- **Invariant:** currency gain per minute does not exceed `economy_earn_cap_per_min`.
- **Metric:** `peak_gain_per_minute`; burst multiple = peak / cap.
- **Threshold:** flag `1.0x`; critical `5.0x` (configurable).
- **Confidence:** sigmoid ramp.

## 6. Confidence aggregation & verdict mapping

- Overall confidence = max signal confidence across actionable findings.
- Verdict mapping (`Advisor`):
  - **Confirmed:** any invariant finding (confidence 1.0, low FP) OR overall `>= 0.75`.
  - **Suspicious:** overall `>= 0.45` but below confirmed threshold.
  - **No Evidence:** detectors evaluated, no actionable findings.
  - **Inconclusive:** required inputs missing (below minimum sample thresholds).

## 7. False-positive control protocol

1. Label every finding `false_positive_risk` ∈ {low, medium, high}.
2. High-FP findings → human-review queue; require a second corroborating signal or replay review before enforcement.
3. Record data gaps explicitly; never silently proceed below minimum sample thresholds.
4. Preserve the full evidence chain for the appeal path.