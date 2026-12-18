---
name: reverse-skill-router
description: Routes reverse engineering, binary analysis, APK/mobile, .NET, JS frontend, firmware, protocol, malware, pwn, EDR bypass, Windows AD, cloud, API, CTF, pentest and reporting tasks to the reverse-skill module that owns the workflow, then drives the module's own toolchain. Use when a task names a binary, APK, IPA, obfuscated JS, PCAP, firmware image, CTF challenge, or a security target, or when the right tool (IDA, radare2, Ghidra, jadx, Frida, dnSpy, Burp) is unclear.
---

# reverse-skill router

Install root: `C:\Users\saka\.config\opencode\reverse-skill`
Modules: `<root>\skills\<module>\SKILL.md`
Tool status: `<root>\skills\tool-index.md` (generated on this machine, 42 tools probed)
Routing source of truth: `<root>\skills\config\routing.json` (44 rules, R0–R45)

Route first, then open the module's `SKILL.md` and execute its `ACTION REQUIRED`
block. The module owns the commands; this file only picks the module.

## Ladder

```text
1. classify the task → PRIMARY module (table below)
2. state the chosen module + one-line reason
3. open <root>\skills\<module>\SKILL.md → ACTION REQUIRED
4. check <root>\skills\tool-index.md for the tool; missing → bootstrap only
   through <root>\skills\scripts\bootstrap-manifest.json
5. record evidence → finding → path in the case directory
```

One-shot triage (Windows):

```powershell
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\master-route.ps1 -Hint "<task>" -ProjectRoot "<analysis project>"
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\case-init.ps1 -Hint "<task>" -CaseName "<case>" -ProjectRoot "<analysis project>"
```

`master-route.ps1` writes `work/master-route-<ts>/route-scope.md`; `case-init.ps1`
writes `work/<case>/` with scope, timeline and workitems. The pack's own scope
gate lives in `<root>\skills\ops\scope-contract.md` and is a pack convention, not
a workspace rule.

## Module map

| Module | Scope |
|---|---|
| `reverse-engineering` | generic RE, anti-debug, OLLVM, unknown binaries, CTF crypto |
| `reverse-engineering/dsl-vm-reverse` | JS DSL / opcode VM / risk-control engines |
| `apk-reverse` | APK unpack, jadx, smali patch, repack, Frida hook, native .so |
| `mobile-reverse` | Android + iOS, Objection, SSL pinning, root detect, MASTG |
| `js-reverse` | frontend signing chains, CDP, runtime sampling, env rebuild |
| `browser-extension-reverse` | extension manifests, workers, credential surfaces |
| `dotnet-reverse` | .NET assemblies, dnSpy, de4dot, ConfuserEx, IL patch |
| `go-rust-reverse` | stripped Go/Rust, pclntab, panic strings |
| `macos-reverse` | Mach-O, codesign, ObjC/Swift recovery |
| `ida-reverse` | IDA Pro deep work, IDA MCP |
| `ghidra-reverse` | Ghidra headless/GUI, decompiler, MCP |
| `binary-ninja-reverse` | Binary Ninja HLIL/MLIL/LLIL, Python API |
| `radare2` | r2/rabin2/rasm2/radiff2 CLI work |
| `binary-diff` | cross-version symbol migration, bindiff, PDB |
| `patch-diff-exploit` | N-day diff → PoC → weaponized module |
| `pwn-chain` | ROP, heap, pwntools, libc-database, working exploit |
| `malware-analysis` | static/dynamic/behavioral, IOC, YARA, Sigma, sandbox |
| `edr-bypass-re` | hook tables, ETW, AMSI, syscalls, Hell's Gate, stack spoof |
| `protocol-reverse` | custom binary protocols, Protobuf/gRPC, WebSocket, PCAP |
| `firmware-pentest` | firmware extract, emulate, exploit chain, AFL++ |
| `hardware-security` | UART/JTAG discovery, debug pads, secure boot |
| `ot-ics` | Purdue zoning, PLC/SCADA exposure, industrial protocols |
| `windows-ad` | Kerberos, AD CS, BloodHound paths, NTLM relay, domain privesc |
| `identity-federation` | SAML, OIDC, OAuth2 flows, SSO misconfig, token confusion |
| `cloud-k8s` | metadata SSRF, IAM misconfig, container escape, RBAC |
| `database-security` | PG/MySQL/MSSQL/Mongo/Redis exposure, UDF paths |
| `api-security` | REST/GraphQL/WebSocket/SOAP, BOLA/IDOR, JWT/OAuth |
| `supply-chain-security` | SBOM, SCA, CI/CD, image provenance |
| `llm-security` | prompt injection, tool abuse, RAG exposure, agent chains |
| `code-audit` | Semgrep, CodeQL patterns, dangerous API hunting |
| `threat-hunting` | Sigma/YARA detection engineering, SIEM queries |
| `threat-intelligence` | OSINT, IOC enrichment, campaigns |
| `digital-forensics` | memory dumps, disk timelines, PCAP, IR preservation |
| `email-security` | phishing analysis, SPF/DKIM/DMARC, BEC, mailbox tokens |
| `wifi-wireless` | Wi-Fi capture, WPA handshake, rogue AP, deauth |
| `radio-sdr` | RF signal ID, replay feasibility, wireless protocols |
| `thick-client` | desktop client storage, update channels, IPC, trust boundaries |
| `browser-automation` | Playwright + Windows UIA desktop automation |
| `pentest-tools` | Nmap/Nuclei/SQLMap/FFuf/Hashcat/Pentest Swarm, SRC hunting |
| `pentest-tools/src-hunter` | bug-bounty 5-stage workflow, 19 attack playbooks |
| `attack-chain` | multi-stage red-team path orchestration |
| `case-review` | evidence-graph audit, artifact hash verification |
| `docs-generator` | reports, READMEs, writeups |
| `diagram-generator` | Mermaid/Graphviz/PlantUML |
| `ctf-sandbox` | CTF/AWD single entry; sidecar `CTF-Sandbox-Orchestrator/` (42 sub-skills) |
| `ops/` | scope contract, roles, timeline, evidence chain, supply chain gate |

No strong keyword match → `reverse-engineering` (R0), then read
`<root>\skills\routing.md` for the full three-axis matrix.

## Tool index

`<root>\skills\tool-index.md` is generated per machine and lists what is actually
installed. Regenerate after installing tools:

```powershell
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\refresh-tool-index.ps1
```

Capability bootstrap (installs only manifest-listed tools, client config stays
opt-in):

```powershell
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\bootstrap-reverse.ps1 -List
```

## Verification

```powershell
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\test-routing.ps1
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\verify-routing-coherence.ps1
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\smoke.ps1
```

## Update

```powershell
git -C C:\Users\saka\.config\opencode\reverse-skill pull
powershell -NoProfile -File C:\Users\saka\.config\opencode\reverse-skill\skills\scripts\refresh-tool-index.ps1
```
