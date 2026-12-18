---
name: perf-profiling
description: Measure before optimizing — baseline, benchmark methodology, flamegraph reading, allocation and lock profiling, latency percentiles, and a budget for the fix. Use when something is "slow", when a benchmark claim needs proof, or before shipping a hot-path change. Compose with systematic-debugging and verification-before-completion.
---

# Perf Profiling

No optimization without a number. The first deliverable of this skill is a measured baseline, not a patch.

## Step 1: name the metric

"Slow" is not measurable. Pick one:

| Symptom | Metric |
|---|---|
| Feels laggy | p50 / p95 / p99 latency of the user-visible action |
| Throughput wall | requests or ops per second at fixed concurrency |
| Burns CPU | CPU time per operation, and total CPU across the run |
| Memory pressure | peak RSS, allocation rate (MB/s), GC pauses |
| Startup | wall time to first useful output |
| Disk/network | bytes moved per operation |

Two numbers, always: **the current value** and **the target you would accept**. Without a target there is no finish line and the work becomes rewriting for the sake of it.

## Step 2: get a baseline that repeats

A single run is an anecdote. A benchmark is a run whose variance you know.

```bash
# wall time, repeated, report all runs not the best one
for i in 1 2 3 4 5; do /usr/bin/time -f "%e s  %M KB" ./target/release/app --bench; done

# hyperfine: warmup, repeats, statistics built in
hyperfine --warmup 3 --runs 10 './target/release/app --bench'

# controlled input, same machine, same governor
taskset -c 2 ./app --bench
```

Rules that make a baseline trustworthy:

- Same machine, same power state, same background load. A laptop on battery is a different computer.
- Warm up caches and JIT before measuring — the first run is never the number.
- Repeat at least five times. Report the distribution, never the minimum.
- Fix the input. A benchmark that takes a random workload measures the workload.
- Note the environment with the number: CPU model, core count, compiler, build flags, runtime version. A number without its environment is not reproducible.

## Step 3: profile, do not guess

Guessing where time goes is wrong often enough that it cannot be the method.

**Sampling profiler (default choice)** — finds the hot function without instrumenting anything:

```bash
perf record -F 999 -g -- ./app --bench
perf report --stdio --sort=dso,symbol | head -40
perf stat ./app --bench          # IPC, cache misses, branch misses
```

`perf stat` answers "is it compute-bound or memory-bound" before any code reading happens: high IPC means compute, high `cache-misses` with low IPC means the data layout is the problem, not the algorithm.

**Flamegraph** — the visual form of the same samples. Width is time, not call count. Read it by finding the widest stack that ends in code you can change.

```bash
perf script | stackcollapse-perf.pl | flamegraph.pl > out.svg
```

**Language-specific**:

| Stack | Tool |
|---|---|
| Rust | `cargo flamegraph`, `criterion` for benches, `dhat` for allocation |
| C/C++ | `perf`, `valgrind --tool=callgrind` (accurate, slow), `heaptrack` |
| Go | `pprof` (`-cpuprofile`, `-memprofile`), `go test -bench . -benchmem` |
| JVM | JFR (`-XX:StartFlightRecording`), async-profiler, `-Xlog:gc*` |
| Python | `py-spy record`, `cProfile`, `scalene` for native+memory |
| Node | `node --cpu-prof`, `clinic flame` |
| .NET | `dotnet-trace`, `dotnet-counters`, BenchmarkDotNet |

**Allocation vs CPU** are different problems with different fixes. Allocation profiler first when RSS grows or GC dominates; CPU profiler first when the process is pinned but memory is flat.

**Lock contention** shows up as CPU idle with high latency. `perf lock` (Linux), or a thread-state sampler. Fixing it is usually removing the shared state, not adding a faster lock.

## Step 4: read the profile correctly

- **Self time vs total time.** The function at the top of a wide stack is self time — that is where the cycles are. A function appearing everywhere with small self time is a caller, not the cost.
- **Inlining hides frames.** A leaf you cannot see may be inlined into its caller; compile with debug symbols and check the disassembly before concluding.
- **Sampling frequency limits resolution.** At 999 Hz, anything under ~1 ms is noise. Do not optimize a 0.2% frame.
- **Steal-the-flame rule:** the widest frame you can actually change is the only one worth changing. A wide frame inside the standard library usually means your call pattern, not the library.
- **Amdahl applies.** Speeding up 10% of the runtime by 90% yields 9% overall. Say the expected total gain before writing the patch.

## Step 5: fix, then re-measure with the same harness

```bash
git stash            # or check out the baseline commit
<baseline command>   # confirm the old number still reproduces
git stash pop
<baseline command>   # the new number, same harness
```

Report the delta, not the absolute. "p99 240 ms → 61 ms on the same 10k-item input, 10 runs" is a result. "Much faster now" is not.

Regression guard: turn the benchmark into a test with a threshold generous enough not to flake (e.g. fail at 2× the measured value), or keep a dated results file in the repo.

## Common real causes, in order of frequency

1. **N+1 I/O** — a loop issuing one query or one syscall per item. Batch it.
2. **Accidental O(n²)** — a `contains` inside a loop over a list, a string concat in a loop, a re-sort per iteration.
3. **Allocation in the hot path** — temporary strings, boxed primitives, per-frame vectors. Reuse or pool.
4. **Wrong data structure** — linear scan where a map belongs, tree where a vec belongs.
5. **Serialization on the hot path** — JSON encode/decode per item, deep copy per call.
6. **Contention** — one global mutex where sharded state would do.
7. **Cache-hostile layout** — array of pointers instead of array of structs; chasing a linked list per element.
8. **Unnecessary work** — recomputing a constant per iteration, logging at debug level that is formatted anyway.

Algorithmic complexity first. Constant factors are the last 20% and only worth it after the first 80%.

## Anti-patterns

- Optimizing without a profile ("this looks slow").
- Microbenchmarking in a harness that does not resemble the real workload (dead-code elimination will delete your benchmark body if the result is unused — use `std::hint::black_box` / `BenchmarkDotNet` / `b.ResetTimer`).
- Reporting the best run of ten.
- Changing two things and attributing the gain to one.
- Adding a cache before measuring the miss rate.
- Parallelizing a memory-bound loop.

## Compose with

- `systematic-debugging` — perf work is debugging with a timer.
- `verification-before-completion` — the re-measured number is the evidence.
- `test-writer` — the regression guard benchmark.
- `code-review` — a perf patch needs the before/after in the description.
- `data-analysis` — when the profile output needs aggregation rather than eyeballing.