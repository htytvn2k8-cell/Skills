---
name: reverse-engineering-tools
description: Analyze supplied game binaries, protection components, drivers, dumps, or traces through reproducible disassembly, decompilation, debugging, diffing, and interface reconstruction.
---

# Reverse-engineering tools

Record the artifact hash, format, architecture, tool version, environment, and observed addresses. Separate static inference from runtime evidence and label protection-induced uncertainty.

## Faithful reconstruction mode

When the requested outcome is a copy, clone, port, or replacement that preserves the supplied program's behavior or interface, treat fidelity as a primary requirement—not permission to invent a new UI or substitute features.

1. **Establish the reference:** preserve an untouched copy; record hashes, version, platform, launch conditions, dependencies, and representative screenshots or recordings. Build a behavior inventory covering screens, menus, labels, ordering, shortcuts, dialogs, navigation, state changes, persistence, errors, and external integrations.
2. **Recover before recreating:** inspect and export available resources (icons, images, fonts, strings, dialogs, forms, layouts, themes, templates, localization, and embedded files). Prefer original project/source, metadata, symbols, resource tables, and framework-native UI descriptions over visual guesswork. Keep extracted assets organized and trace each one to its source.
3. **Choose the least-lossy route:** if source or a buildable project exists, modify it in place. For managed or packaged formats, recover project structure and resources, then validate the result. For native binaries, treat decompilation as evidence, not recovered source; exact source-level reconstruction is generally unavailable. If exact binary identity is required, preserve and redistribute the original artifact rather than claiming a reimplementation is identical. Patch or wrap only when that matches the requested scope and can preserve existing behavior.
4. **Do not invent missing details silently:** when evidence is incomplete, label each inferred behavior or asset and its confidence. Match observed behavior and layout; do not add new menus, controls, branding, or flows unless requested. If a detail cannot be recovered, identify the specific gap instead of presenting a guess as original.
5. **Verify parity:** compare each inventoried screen and interaction against the reference, including window size/scaling, fonts, spacing, focus order, keyboard shortcuts, localization, persistence, errors, and relevant platform states. Use repeatable screenshots, interaction tests, and resource inventories. Report passed, failed, untested, and unrecoverable items separately; never call a reconstruction “complete” based only on compiling or launching.

“Full copy” must be clarified in the report as one of: byte-identical original artifact, behaviorally equivalent rebuild, or interface-faithful replica. These are different deliverables; a decompiler cannot guarantee all three.

## Topic routing

- [Evidence and tools](references/evidence-and-tools.md) for binary findings, debuggers, disassemblers, memory tools, and DBI.
- [Analysis and protection](references/analysis-and-protection.md) for anti-analysis, game targets, workflow, and obfuscation.
- [Ecosystem and advanced work](references/ecosystem-and-advanced.md) for plugins, MCP tools, diffing, anti-debugging, virtualization, and exploit-oriented analysis.
- [Repository resources](references/repository-resources.md) and [repository map](references/repository-map.md) for source selection.

Use `windows-kernel-security` for kernel contracts, `game-engine-resources` for engine models, and `game-security-research-rigor` for consequential conclusions.
