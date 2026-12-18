---
name: minecraft-cheats
description: Source-driven Minecraft cheat work. Routes every question to a verified local source or reference repo (Fabric mixin client, JVM agent, JNI/JVMTI internal DLL, Bedrock packet relay, Grim/Vulcan/NCP checks) instead of improvising. Use for Minecraft cheat clients, module design, and AC bypass research; compose with cheat-development, game-math, gui, anticheat-bypass.
---

# Minecraft Cheats — source-routed

No numbers, descriptors, packet ids or offsets are invented here. Every claim has a file behind it. Read the source before writing the line.

## Where the sources live on this machine

| Source | Path | Use for |
|---|---|---|
| Repo descriptions (10 languages, EN is canonical) | `C:\Users\saka\.config\opencode\awesome-game-security\description\<owner>\<repo>\description_en.txt` | what a reference implementation actually does, exact stack, exact module set |
| Category catalog | `C:\Users\saka\.config\opencode\awesome-game-security\README.md` (`Game:Minecraft` at line ~3442) | repo discovery, 87 Minecraft lines |
| Curated overview | `...\wiki\overviews\game-hacking.md` (~lines 2690–2740) | Minecraft offensive lane, full sentence-level detail |
| AC overview | `...\wiki\overviews\anti-cheat.md` (lines 324–486, 1310–1372) | server AC and screenshare/scanner side |
| Bedrock mobile lane | `...\wiki\overviews\mobile-security.md` (line ~709) | Bedrock MITM clients |
| Graphics lane | `...\wiki\overviews\graphics-api.md` (line ~483) | injected DX11/OpenGL clients |

Grep recipe, when adding a new reference:

```powershell
$d="C:\Users\saka\.config\opencode\awesome-game-security\description"
Select-String -Path "$d\*\*\description_en.txt" -Pattern 'Minecraft' | Select-Object -ExpandProperty Path
```

If a repo is not in `description\`, it is not sourced — check `README.md` first, and only then the live upstream.

## Reference implementations, by lane

Each entry is the exact stack as written in its local description file. Cite the file, not memory.

**Fabric mixin client** — `sky-pixel-Sp\cheat-minecraft` (SkyOP Client)
Java, Fabric Loader, Loom, Gradle, mixins. JSON profiles, multi-language strings, unit tests for config codecs. KillAura, TriggerBot, AutoClicker, flight, speed, entity ESP, HUD panels, inventory automation (auto eat, armor, tool select, refill, fishing). Inventory actions go through vanilla client actions the server can reject — the authors document multiplayer limits instead of claiming bypass.

**JVM agent overlay** — `hhhhhffd\_k0t1k-overlay`
Single fat JAR, attaches as a Java agent, **no Minecraft class patches**. Byte Buddy hooks on LWJGL swap / present / input. Vanilla, Fabric, Forge, NeoForge, ~1.8 → current, OpenGL or Vulkan, GLSL/SPIR-V through the game's own LWJGL stack.

**JVM attach + in-process agent** — `liuyyx\nocturne-client`
One JAR that is both external injector and in-process agent. **1.8.9 → 26.3** per-version mapping tables for vanilla/Fabric/Forge/NeoForge, gameplay code kept on Mojmap-style names. Java 8 bytecode modules, Gradle, ASM transformers for frame hooks, draw callbacks, input blocking. Python tooling generates and verifies the mapping JSON. Render path: LWJGL2 fixed pipeline, modern GL core, or the game's own GUI extractor.

**Legacy 1.8 MCP client** — `unleg1t\Yuri`
Java/Gradle, full 1.8 launch environment and asset bundle (resource index, blockstates, models, shaders, textures, cached skins), MCP-style runtime layout. Per `game-hacking.md` it carries Watchdog/Polar/Grim bypass modules — that module list is the useful part, read it there.

**Native internal DLL, JNI/JVMTI** — `inpeacedTeams\phantom-client`
C++20, Windows DLL into Lunar Client 1.8.9. JNI + JVMTI resolve **obfuscated** Minecraft classes and fields. MinHook on `wglSwapBuffers`, Dear ImGui overlay, header-only module layout. Dedicated click scheduler for human-like CPS, keybind input simulation, server-specific AC profiles.

**Native internal DLL, DX11** — `AnarchDevelopment\aegledll`
C++ + HLSL shaders, MinHook, ImGui DirectX 11 backend, pattern scanning. reach/hitbox, auto-sprint, timer, ClickGUI, fullbright, motion blur, keystrokes, FPS/ping, config manager, animated array-list, blur menu shaders, optional IRC networking.

**Bedrock packet relay** — `adanainv3-creator\OxClient`
Kotlin/Android, sits between game and server via local packet relay, embeds CloudburstMC Bedrock protocol codecs + NBT for multi-version parsing. Microsoft device-code login, KillAura/CrystalAura/fly/speed, ESP/FOV overlays, packet listeners + event bus, LAN broadcasting.

**Server-side AC to read before writing a module**
- `GrimAnticheat\Grim` — Java/Kotlin, detailed movement simulation, world replication, latency-aware validation, heavily async multithreaded.
- `NoCheatPlus\NoCheatPlus` — movement, block break/place, inventory, chat, packet-rate; configurable cancel/log/setback.
- `XuanXuan-ZhengGui\Minecraft-Anti-Cheat` — 13 movement/combat/block/packet modules, GCD rotation analysis, physics simulation with confidence scoring, AC-bridge with Grim/NCP/Vulcan/Matrix/Spartan.
- `ManInMyVan\Minecraft-Anticheat-List` — the index across Bukkit/Sponge/Fabric/Forge/Nukkit/PocketMine, Java + Bedrock.
- `StarBloomMinecraft\BlarionAntiCheat`, `Visual1mpact\Paradox_AntiCheat`, `TheNINJALLO\endstone-paradox`, `Eangly99\AstroX-AntiCheat` — Bedrock behavior-pack / Nukkit / Geyser / Endstone lanes.

## Compose with the universal skills

Do not restate these; load them:

| Need | Skill |
|---|---|
| Skeleton, w2s, Present/GL hook plumbing, overlay/input | `cheat-development` |
| View matrix, projection, FOV circle, smoothing math | `game-math` |
| Where each AC checks and the kernel-vs-usermode shape | `anticheat-bypass` |
| Server-side statistical/behavioral detection (aim telemetry, CPS distribution) | `behavioral-evasion` |
| ImGui/internal menu vs external overlay, streamproof | `gui` |
| Engine object-model questions | `game-engine-teardown` |
| Driver/ring0, handle stripping if a native client needs it | `windows-kernel-security` |
| Static/dynamic RE of a shipped client, devirtualisation | `reverse-engineering-tools`, `protector-triage` |
| Runtime hooks on Android (Bedrock mobile) | `frida-instrumentation` |
| Wire-level capture and framing of Bedrock/Java traffic | `protocol-teardown` |

## Mapping discipline (the only rule that prevents silent breakage)

Three namespaces coexist: **Mojmap** (Mojang official), **Intermediary** (`class_310`-style, Fabric runtime), **Yarn** (Fabric dev). 1.8–1.16.5 additionally has **MCP/SRG**. Source for this: `nocturne-client`'s per-version tables and the standard Fabric toolchain.

- Write code against Mojmap, let the build remap. A literal `net/minecraft/client/Minecraft` in a production jar means the remap did not run.
- Under a Java agent, class names arrive in intermediary form — `nocturne-client` matches both and ships mapping tables per version; that table is the pattern to copy, not to reinvent.
- Verify every class, field and descriptor against current mappings (Linkie / mappings viewer / the decompiled jar) before writing it. If it is unverified, it is `FILL:` with the lookup path, never a guess.

## What to read for each question

| Question | Go read |
|---|---|
| How does a modern Fabric client lay out modules and config | `sky-pixel-Sp\cheat-minecraft` description + repo |
| How to hook OpenGL/Vulkan without touching game classes | `hhhhhffd\_k0t1k-overlay` |
| How to support many versions from one jar | `liuyyx\nocturne-client` |
| How a legacy 1.8.9 client is packaged | `unleg1t\Yuri` |
| How to resolve obfuscated classes from native code | `inpeacedTeams\phantom-client` |
| How to do a DX11 ImGui internal with pattern scan | `AnarchDevelopment\aegledll` |
| How a Bedrock relay parses and mutates packets | `adanainv3-creator\OxClient` |
| What a modern server actually validates | `GrimAnticheat\Grim`, `XuanXuan-ZhengGui\Minecraft-Anti-Cheat` |
| Which AC exists for which platform | `ManInMyVan\Minecraft-Anticheat-List` |
| What screenshare/scanner forensics look for | `wiki\overviews\anti-cheat.md` lines ~1246–1252 |

## Delivery rule

Build from a named source. If a module's mechanism is not covered by a local description or a loaded universal skill, search the upstream repo (or the live web) first, then write it — and record where the fact came from. A wrong descriptor presented as real costs more than a named gap. When a value is missing: mark `FILL:`, write everything else, give the lookup recipe.

## Unknown → search, don't guess

Mapping names, packet ids and mixin descriptors rotate per release. If this file and the repo disagree, the repo wins — and update this file.