# OvO 火绒 6 自定义防护规则

火绒安全软件 6.0 自定义防护（HIPS）规则集，按软件和功能拆分，按需导入。

规则默认处理方式均为“询问”，不会静默拦截。带有同名 `_自动处理.json` 的规则请成对导入，否则正常软件访问自身数据时会出现频繁弹窗。

## 导入方式

打开火绒 6 → 防护中心 → 系统防护 → 自定义防护（需开启开关）→ 点击设置图标：

1. 在「自定义规则」中导入主规则（`*.json`）。
2. 如果有配套的 `*_自动处理.json`，切到「自动处理」中导入。

想一次性全导可以直接用 `All-in-One/all-in-one.json` 和 `All-in-One/all-in-one_自动处理.json`（不含 `Personal/`），也可以运行合并脚本按需排除不需要的目录或文件：

```bash
python scripts/merge_rules.py
python scripts/merge_rules.py --exclude Network/DNS保护.json Browser/浏览器无头模式防御.json
```

## 规则说明

### Browser

自动处理默认放行 `Program Files` / `Program Files (x86)` 下的官方主程序；单用户安装（`AppData\Local`）或自定义路径的浏览器需自行在弹窗中放行。

- `Chrome保护.json`（含自动处理）：保护用户数据不被读取、组策略防强装扩展、防 AppData 伪装投放
- `Edge保护.json`（含自动处理）：保护用户数据不被读取与组策略防篡改
- `Firefox保护.json`（含自动处理）：保护配置目录、`cert9.db` 证书库、`policies.json`、`autoconfig.js` 及组策略
- `Helium保护.json`（含自动处理）：保护 Helium 用户数据及防 AppData 伪装投放
- `浏览器无头模式防御.json`：拦截 `--headless` / `-headless` 启动（日常用 Playwright / Puppeteer 可不导）
- `浏览器远程调试防御.json`：拦截 `remote-debugging-*` / `marionette` / `start-debugger-server`（日常用 CDP 调试可不导）
- `浏览器加载扩展防御.json`：拦截 `--load-extension` / `--disable-extensions-except` 静默加载扩展
- `浏览器快捷方式保护.json`：保护桌面、开始菜单、任务栏的浏览器快捷方式

### IM

- `Discord保护.json`（含自动处理）：保护用户数据与 `settings.json`，防御 `Update.exe` / `Discord.exe` / `app.asar` / `discord_desktop_core` / DLL 注入（客户端更新时会询问一次）
- `Telegram保护.json`（含自动处理）：保护官方 Telegram Desktop 的 `tdata`、主程序及目录 DLL
- `AyuGram保护.json`（含自动处理）：保护 WinGet 安装版 AyuGram 的 `tdata`、主程序及目录 DLL

### Steam

- `Steam保护.json`（含自动处理）：保护 `local.vdf` / `config.vdf` / `loginusers.vdf`、客户端本体与常见劫持 DLL，拦截假红信调试启动（含 `.cef-enable-remote-debugging` 文件方式）
  - 自动处理默认为 `C:\Program Files (x86)\Steam\steam.exe`，如装在其他盘符请先改路径再导入

### PowerShell

- `PowerShell无文件执行防御.json`：拦截 PowerShell / pwsh 的远程下载执行、IEX、编码命令（`-e` / `-enc` / `-EncodedCommand` 等）
- `PowerShell释放文件保护.json`（含自动处理）：拦截向 `AppData`、`Users\Public`、`Windows\Temp`、`ProgramData` 释放可执行文件、脚本与常见压缩包/镜像，自动放行 `__PSScriptPolicyTest_*.ps1/.psm1`
- `PowerShell启动脚本保护.json`：保护各作用域 `*profile*.ps1` 启动脚本及用户 `Modules` 目录

### Network

- `Hosts保护.json`：保护 `hosts` 文件及注册表 `DataBasePath`
- `DNS保护.json`：保护 IPv4/IPv6 DNS、NRPT、Win11 DoH 及 `netsh`/PowerShell 改 DNS 命令（频繁切换 VPN/TUN 代理可能会弹窗）
- `代理设置保护.json`（含自动处理）：保护 WinINet / WinHTTP 代理与 WPAD 设置，自动放行 `WinHttpAutoProxySvc`
- `系统证书库保护.json`（含自动处理）：拦截 `certutil` 导入证书及篡改 `ROOT` / `AuthRoot` / `TrustedPublisher` 证书库，自动放行 `CryptSvc`
- `防火墙设置保护.json`：拦截通过 `netsh advfirewall` 或 PowerShell 关闭 Windows 防火墙及添加放行规则（安装联机游戏或服务软件时可能会弹窗）

### Credentials

- `Windows系统凭据保护.json`（含自动处理）：拦截 `reg save` 导出 SAM/SYSTEM/SECURITY 与 `vaultcmd /listcreds`，保护系统 `Credentials` / `Vault` / DPAPI `Protect` 目录，自动放行系统 `lsass.exe` 与 `svchost.exe`
- `SSH密钥保护.json`（含自动处理）：保护 `.ssh` 目录私钥防读取以及 `authorized_keys` / `config` 防篡改，自动处理包含 Windows OpenSSH 与 Git SSH

### Execution

- `ClickFix防御.json`：拦截 `explorer.exe` 拉起带参 `cmd` / `powershell` / `pwsh` / `mshta` / `conhost --headless` / `wscript` / `cscript` / `wt` / `curl`（双击 `.bat`/`.cmd` 也会触发询问）
- `高危LOLBins防御.json`：拦截 `mshta`、`msiexec` 远程安装、`rundll32` 加载 UNC 路径、`hh` 远程路径、`forfiles`、`pcalua`、`MpCmdRun -DownloadFile`

### System

- `UACBypass防御.json`：防御 UAC 注册表劫持（含 `_Classes` 与环境变量/CLR 劫持）、Mock 目录、`RecentViews`、高危 COM CLSID、`cmstp`、`SilentCleanup`
- `UAC自动提权程序监控.json`：监控 `fodhelper` / `computerdefaults` / `sdclt` / `wsreset` / `eventvwr` 等高危自动提权程序启动（打开事件查看器等自带工具时会提示）
- `UWP调试持久化保护.json`：防御通过 `DebugInformation` 与 `PackagedAppXDebug` 注入的 UWP 调试器持久化
- `畸形路径与保留名防御.json`：拦截强行创建 Windows 保留名文件/目录（`CON`/`NUL`/`AUX`/`PRN`/`COM1–9`/`LPT1–9`）、末尾空格/句点目录、NTFS 隐藏数据流（ADS）释放高危文件及用户注册表符号链接
- `WMI持久化防御.json`：拦截通过 PowerShell / `wmic` 创建 WMI 永久事件订阅（`__EventFilter`、`CommandLineEventConsumer`、`ActiveScriptEventConsumer`、`__FilterToConsumerBinding`）
- `防备份销毁与清日志.json`：拦截 `wbadmin` / PowerShell 删除系统备份与卷影副本，以及 `wevtutil` / PowerShell 清空事件日志
- `核心环境变量保护.json`：保护用户与系统级 `ComSpec`、`PATHEXT` 环境变量不被篡改
- `高权组提权防御.json`：拦截通过 `net` / `net1` / PowerShell 将账号加入 `Administrators` 或 `Remote Desktop Users` 组
- `Windows Defender保护.json`（含自动处理）：保护 Defender 排除项、配置与相关系统服务，拦截通过 PowerShell / WMIC / `sc` / `fltmc` / `MpCmdRun` 关闭或篡改 Defender

### Personal

个人自用环境规则，非对应环境无需导入：

- `VS编译环境vcpkg_自动处理.json`：配合 `PowerShell无文件执行防御.json`，放行 Visual Studio `vcvars*.bat` / `VsDevCmd.bat` 调用 PowerShell（建议导入后按实际使用的 `vcpkg.exe` / IDE 收窄父进程）
