# 逆向工具索引

- 扫描时间: 2026-11-09 01:58:08 +09:00
- 路由入口: `SKILL.md` → `routing.md` → 对应子 skill
- 说明: 本表由 `skills/scripts/refresh-tool-index.ps1` 自动生成，用于各 Agent 客户端的路由和工具路径确认。
- 注意: MCP-only 能力的工具可用性与运行时分开计算；`npx` 只代表 npm MCP 的运行条件，不能单独让 jshookmcp / reqable-mcp 变成可用或 Ready。

| 工具 | 归属 skill | 作用 | 可用 | 路径 | 版本 | 来源 | 脚本引用 |
|---|---|---|---|---|---|---|---|
| jadx | apk-reverse | Java 反编译 | yes | C:\Users\saka\Tools\jadx\bin\jadx.bat | — | Get-Command | apk-reverse/scripts/decode.ps1 |
| apktool | apk-reverse | APK 解包与重建 | yes | C:\Users\saka\Tools\apktool\apktool.bat | — | Get-Command | apk-reverse/scripts/decode.ps1<br>apk-reverse/scripts/rebuild-sign-install.ps1 |
| adb | apk-reverse | 设备连接与 logcat | no | — | — | Missing | apk-reverse/scripts/rebuild-sign-install.ps1 |
| java | apk-reverse | 运行 jar 与 Java 工具链 | yes | C:\Users\saka\Tools\jdk-21.0.13+9\bin\java.exe | — | Get-Command | apk-reverse/scripts/decode.ps1 |
| apksigner | apk-reverse | APK 签名 | no | — | — | Missing | apk-reverse/scripts/rebuild-sign-install.ps1 |
| zipalign | apk-reverse | APK 对齐 | no | — | — | Missing | apk-reverse/scripts/rebuild-sign-install.ps1 |
| idalib-mcp | ida-reverse | IDA Pro idalib MCP HTTP/stdio 服务器 | no | — | — | Missing | — |
| ida-pro-mcp | ida-reverse | IDA Pro MCP CLI / 插件安装器 | no | — | — | Missing | — |
| ida | ida-reverse | IDA Pro 主程序 | no | — | — | Missing | — |
| binaryninja | binary-ninja-reverse | Binary Ninja 商业逆向平台（GUI/Python API） | no | — | — | Missing | — |
| frida | apk-reverse | Frida 动态注入 | yes | C:\Program Files\Python312\Scripts\frida.exe | — | Get-Command | apk-reverse/scripts/frida-run.ps1 |
| frida-ps | apk-reverse | Frida 进程枚举 | yes | C:\Program Files\Python312\Scripts\frida-ps.exe | — | Get-Command | apk-reverse/scripts/frida-run.ps1 |
| r2 | radare2 | radare2 主分析器 | yes | C:\Users\saka\Tools\radare2\bin\r2.bat | radare2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/scripts/recon.ps1 |
| rabin2 | radare2 | 二进制侦察 | yes | C:\Users\saka\Tools\radare2\bin\rabin2.exe | rabin2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/scripts/recon.ps1 |
| rasm2 | radare2 | 汇编/反汇编 | yes | C:\Users\saka\Tools\radare2\bin\rasm2.exe | rasm2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/SKILL.md |
| radiff2 | radare2 | 二进制差分 | yes | C:\Users\saka\Tools\radare2\bin\radiff2.exe | radiff2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/SKILL.md |
| rahash2 | radare2 | 哈希与校验 | yes | C:\Users\saka\Tools\radare2\bin\rahash2.exe | rahash2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/SKILL.md |
| rax2 | radare2 | 进制与位运算转换 | yes | C:\Users\saka\Tools\radare2\bin\rax2.exe | rax2 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/SKILL.md |
| r2pm | radare2 | radare2 插件管理 | yes | C:\Users\saka\Tools\radare2\bin\r2pm.exe | r2pm 6.2.4 +1 abi:152 @ windows-x86_64 | Get-Command | radare2/SKILL.md |
| r2xsql | radare2 | radare2 SQL 查询工具 | no | — | — | Missing | radare2/SKILL.md |
| r2xsql-full | radare2 | radare2 SQL 查询工具（完整版） | no | — | — | Missing | radare2/SKILL.md |
| r2mcp | radare2 | radare2 MCP 协议分析 | no | — | — | Missing | radare2/SKILL.md |
| radius2 | radare2 | radare2 符号执行与动态分析 | no | — | — | Missing | radare2/SKILL.md |
| python | reverse-engineering | 辅助脚本执行 | yes | C:\Program Files\Python312\python.exe | — | Get-Command | apk-reverse/scripts/frida-run.ps1<br>case-review/scripts/review_case.py |
| pip | reverse-engineering | Python 包管理 | yes | C:\Program Files\Python312\Scripts\pip.exe | — | Get-Command | — |
| node | js-reverse | 运行 Node 侧 JS 复现与 MCP 客户端 | yes | C:\Users\saka\Tools\node\node.exe | — | Get-Command | js-reverse/SKILL.md |
| npx | js-reverse | 运行临时 npm 包与 MCP 入口 | yes | C:\Users\saka\Tools\node\npx.cmd | — | Get-Command | js-reverse/SKILL.md |
| jshookmcp | js-reverse | 通过 npx 启动 @jshookmcp/jshook MCP（需 MCP 注册；npx 本身不代表该能力已安装） | no | — | — | Missing | js-reverse/SKILL.md |
| reqable-mcp | pentest-tools | 通过 npx 启动 Reqable 桌面客户端 MCP（需 MCP 注册与 Reqable；npx 本身不代表该能力已安装） | no | — | — | Missing | pentest-tools/SKILL.md |
| xquik-mcp | threat-intelligence | 公开 X/Twitter 威胁情报采集的远程 MCP（需客户端登记与 OAuth） | no | — | — | Missing | threat-intelligence/SKILL.md |
| agent-browser | browser-automation | 浏览器自动化（Playwright）：打开页面、点击、填表、爬取、截图 | no | — | — | Missing | browser-automation/SKILL.md |
| analyzeHeadless | reverse-engineering | Ghidra 无头分析（免费 IDA 替代） | yes | C:\Users\saka\Tools\ghidra\support\analyzeHeadless.bat | — | Get-Command | reverse-engineering/SKILL.md |
| jeb-pro | apk-reverse | JEB Pro 商业 Android / ARM 反编译器（需用户自备有效许可证） | no | — | — | Missing | apk-reverse/SKILL.md |
| playwright | browser-automation | Playwright 浏览器引擎 | no | — | — | Missing | browser-automation/SKILL.md<br>browser-automation/scripts/setup.ps1 |
| proxycat | pentest-tools | 代理池管理与轮换 | no | — | — | Missing | pentest-tools/SKILL.md |
| seclists | pentest-tools | Security wordlists | no | — | — | Missing | pentest-tools/SKILL.md |
| pentestswarm | pentest-tools | 群体智能自主渗透与 MCP 执行 | no | — | — | Missing | pentest-tools/SKILL.md |
| nmap | pentest-tools | 端口扫描与服务识别 | no | — | — | Missing | pentest-tools/SKILL.md |
| binwalk | firmware-pentest | 固件提取与分析 | no | — | — | Missing | firmware-pentest/SKILL.md |
| yara | malware-analysis | 恶意软件规则匹配引擎 | no | — | — | Missing | malware-analysis/SKILL.md |
| pwntools | reverse-engineering | CTF pwn 利用开发框架 | yes | C:\Program Files\Python312\Scripts\pwn.exe | — | Get-Command | reverse-engineering/SKILL.md<br>reverse-engineering/patterns-ctf*.md |
| bkcrack | reverse-engineering | CTF ZIP/PKZIP ZipCrypto 已知明文攻击 | yes | C:\Users\saka\Tools\bkcrack\bkcrack.exe | v1.8.1 | Get-Command | reverse-engineering/crypto-decode-tools.md<br>../CTF-Sandbox-Orchestrator/competition-zip-archive/SKILL.md |


---

## 能力状态视图 (Capability Status)

| 能力 | 工具可用 | Ready | MCP 已注册 | 服务在线 | MCP HTTP | 可自动安装 | 安装方式 |
|------|---------|-------|-----------|---------|-----------|---------|
| jadx | ✓ | ✓ | — | — | — | ✓ | github-release-zip |
| apktool | ✓ | ✓ | — | — | — | ✓ | github-release-jar-wrapper |
| jeb-pro | ✗ | ✗ | — | — | — | ✗ | manual |
| frida | ✓ | ✓ | — | — | — | ✓ | pip-package |
| frida-ps | ✓ | ✓ | — | — | — | ✓ | pip-package |
| idalib-mcp | ✗ | ✗ | — | — | — | ✓ | pip-package |
| jshookmcp | ✗ | ✗ | — | — | — | ✓ | npm-mcp |
| reqable-mcp | ✗ | ✗ | — | — | — | ✓ | npm-mcp |
| xquik-mcp | ✗ | ✗ | — | — | — | ✓ | remote-http-mcp |
| anything-analyzer | ✗ | ✗ | — | — | — | ✓ | local-http-mcp |
| idapro | ✗ | ✗ | — | — | — | ✓ | local-http-mcp |
| r2 | ✓ | ✓ | — | — | — | ✓ | github-release-zip |
| rabin2 | ✓ | ✓ | — | — | — | ✓ | github-release-zip |
| adb | ✗ | ✗ | — | — | — | ✓ | winget-package |
| agent-browser | ✗ | ✗ | — | — | — | ✓ | npm-global |
| ghidra-mcp | ✗ | ✗ | — | — | — | ✓ | github-release-zip |
| seclists | ✗ | ✗ | — | — | — | ✓ | git-clone |
| proxycat | ✗ | ✗ | — | — | — | ✓ | git-clone |
| burpsuite-mcp | ✗ | ✗ | — | — | — | ✗ | local-http-mcp |
| pentestswarm | ✗ | ✗ | — | — | — | ✓ | go-install |
| nmap | ✗ | ✗ | — | — | — | ✓ | winget-package |
| binwalk | ✗ | ✗ | — | — | — | ✗ | manual |
| yara | ✗ | ✗ | — | — | — | ✓ | winget-package |
| pwntools | ✓ | ✓ | — | — | — | ✓ | pip-package |
| bkcrack | ✓ | ✓ | — | — | — | ✓ | github-release-zip |

> ✓ = 是 | ✗ = 否 | — = 不适用或未检测

