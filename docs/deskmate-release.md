# DeskMate R8-B / B.1 / B.2 / B.3 构建与交付记录

桌面版本 `0.8.0-preview.1`，Windows 数字版本 `0.8.0.1`，内部 Python 发行包继续为 `likecc 0.2.0`。基线 `main / 112d7b82609b579033593c60e7a92b2266f6869d`；R8-B 至 B.2 的历史产物在源码提交前生成，因此历史包内 `build-info.json` 同时记录基线 SHA、`source_dirty: true` 和实际构建输入清单哈希，不把未提交版本冒充为该 SHA 的干净代码。

独立版和 Setup 均已实际构建。R8-B.1 完成主机专用目录中的首次安装、同版本重装、卸载和测试数据保留核验；真正跨版本升级、干净系统及剩余人工项目仍待验证。当前为本地未签名预览候选，供源码和交付复审，不是公开 Release 或正式稳定版本。

## 最终 Setup 生命周期复验（2026-11-30）

固定业务源码提交为 `4fb7da4391dccee12c2dc31698a2cd6536f08c6f`。安装复验阶段没有修改生产代码、测试、构建脚本或 Git 提交，当时按用户要求将验收文档保留为未暂存修改。本次收尾仅将三份最终验收文档作为独立提交归档，不 amend 原 R8-B 提交。最终二进制在上述干净源码提交上构建，安装后的 `build-info.json` 在首次安装和重装时均核实 `source_revision=4fb7da4391dccee12c2dc31698a2cd6536f08c6f`、`source_dirty=false`。新的文档提交 SHA 只标识验收文档版本，不是现有 EXE/Setup 的构建源码 SHA；本次不修改或重建产物，也不重新生成安装包 SHA256。

实际验收对象为 `dist/DeskMate-Setup-0.8.0-preview.1.exe`，**46,330,485 字节**，SHA256 **`1f587fa43a4c5999214c5e8ac413cd602727e1a685b416088b135babafc09a21`**，Authenticode **NotSigned**。EXE 为 12,636,856 字节，SHA256 `0127ef692e140fa3ce0ad5244c3df81395c121987c182404e6787c2e5818f532`；完整 bundle 为 **410 文件 / 138,894,743 字节**。EXE 仍需旁边的 `_internal`。此前重建曾因所选 Conda 解释器 DLL 搜索路径未就绪而遗漏原生库，该产物在独立运行探针失败后弃用；仅调整构建进程 PATH 后重新构建，7 个原生 DLL 与所选解释器逐项匹配，offscreen/windows 启动及恢复通过。源代码、依赖版本、系统 PATH 均未修改；失败日志和纠正后的构建命令保留于本地交付清单。

本次在 **Windows 10 22H2 / 19045** 主机专用目录执行。用户确认具体目录、AppId、注册表和快捷方式范围后才开始。执行前复查当前用户及机器没有 DeskMate 安装登记、同名快捷方式、默认程序/偏好目录或测试目录冲突。此环境不是干净虚拟机或独立 Windows 账户。

- 程序目录：`C:\Users\28436\AppData\Local\DeskMate-Install-Probe\R8B3-20261130-final\程序 with spaces`。
- 虚构工作区：`C:\Users\28436\AppData\Local\DeskMate-Install-Probe\R8B3-20261130-final\data\probe 工作区\workspace`；测试偏好和日志同在该根的 `data` 内，使用隔离 HOME/AppData/TEMP 与仅 Windows 系统目录的 PATH。
- AppId：`{1D63E7C6-2AF9-4A78-B3C7-8D6AFD7B07F0}`；登记为 `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{1D63E7C6-2AF9-4A78-B3C7-8D6AFD7B07F0}_is1`。
- 开始菜单：`C:\Users\28436\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\DeskMate`；桌面快捷方式：`D:\Desktop\DeskMate.lnk`。
- 卸载仅由本次登记的 `unins000.exe` 执行，核对移除程序文件、卸载器、两处快捷方式和安装登记；保留全部测试数据及安装目录内人工加入的虚构 `user-kept-note.txt`，没有删除真实用户文件。

| 本次操作 | 实际结果 |
| --- | --- |
| 首次安装 | 退出 0；日志明确非管理员、HKEY_CURRENT_USER、64 位模式；410 个程序文件 SHA256 匹配 bundle，快捷方式正确，无安装后自动启动 |
| 安装版启动 | 从安装位置启动，原生 windows 插件；默认工作区选择、缺 Provider 提示、正常离线演示、资源、五页、权限/成果及关闭检查通过；无 Conda/Python PATH、无源码运行依赖 |
| 虚构数据创建 | 1 个任务、1 条记忆、3 条通知、会话与 Markdown 成果；配置只有 providers: []，不含真实凭据；记录 ID、文件大小和 SHA256 |
| 同版本重装 | 退出 0；重装完成且启动应用前，15/15 数据文件哈希相同，无增删改 |
| 重装后恢复 | 新进程读取原任务/记忆/通知/会话 ID，任务仍为 1 个；预期原有状态保持，关闭后共有 18 个证据/数据文件 |
| 卸载 | 退出 0；程序及安装器管理项目移除，后台进程为 0；卸载前后 18/18 文件哈希一致，无增删改 |
| SQLite | schedules.sqlite3、memories.sqlite3、scheduler-lock.sqlite3 的 PRAGMA integrity_check 均为 ok；任务 1、记忆 1、通知 3 |
| 真实升级 | 待验证：此次是 0.8.0-preview.1 同版本重装，没有伪造第二个版本 |

关键保留文件如下；路径相对 `data`，这些文件从首次创建、重装到卸载后均未改变。全部 18 项明细另存 JSON。

| 内容及相对路径 | 字节数 | SHA256 |
| --- | ---: | --- |
| 任务及通知数据库：`probe 工作区/workspace/.likecc/schedules.sqlite3` | 61,440 | `2e7d3c92cc2e5777312c82b28951c42b9ef9dd4c75589b14304560566bb5e256` |
| 记忆数据库：`probe 工作区/workspace/.likecc/memories.sqlite3` | 36,864 | `c70ea9880dbecf70cd170107e7fa21161d24a4daadd04e90025406a453613b8a` |
| 会话：`probe 工作区/workspace/.likecc/sessions/session_20261130_213115_vwz7.jsonl` | 7,876 | `4292f88944e39b4ca70951118203cbaa8eed6db7a21cdda3f883a04d4166345a` |
| Markdown 成果：`probe 工作区/workspace/outputs/bundle.md` | 122 | `6b3b13e9ae8fb0ea5c7e9e7b038f4cf0f9a97ed18aced06b37b11743abe9e9a5` |
| 虚构 Provider 配置：`probe 工作区/workspace/.likecc/config.yaml` | 70 | `6cbcd99f877feff9322a029c7f801a5a367ca3e844e978d03130ddf86893d5c9` |
| 测试应用偏好：`profile/local/DeskMate/preferences.json` | 155 | `80d8ca82a8b6cb1f564e8785e7da714938127865857113f1c28bc6a8d5035317` |

原任务 ID `2c6c188057cf4d038e3d03a2bdc7f851`、记忆 ID `0dd11f0cd5fd4a7fb1af72d4e4d48cab`、通知 ID `7c6447aa4e5e4da58f3da0e5f1dc895f`、会话 `session_20261130_213115_vwz7` 已核对保留。数据均为本轮虚构测试资料。

完整记录位于 `.r1-verification/r8b3/final-lifecycle/`：`first-install/reinstall/uninstall.log` 记录实际安装命令与退出状态；对应 JSON 记录系统项目和构建身份；`installed-create/after-reinstall/installed-reopen/before-uninstall/after-uninstall.json` 记录逐文件 SHA256、SQLite 完整性和 ID。安装前确认与安装后主机核验分别为 `final-host-preflight-confirmation.json`、`final-host-cleanup.json`。测试数据按约定保留。

历史哈希与结果分开归档：B.1 的 `60918936e60a12c60890442194b777cdf3e92a8a3f70dd2f4bd6bb7c543cd010`、B.3 提交前的 `a45049e6ca719183f103b0bf4f49ed3f0681aac85005ff3f4281d1bd894b27cc`、本节最终 `1f587fa4…` 各有自己的安装证据，不能互相替代。最终 EXE/ZIP/Setup 哈希和两轮生命周期汇总见被忽略的 `dist/DeskMate-0.8.0-preview.1-delivery.json`、`.md`。

本轮只重新执行最终安装专项，没有重复源码全量回归。当天 R8-B.3 已实际完成 Windows **1040 passed / 6 skipped、SubAgent 90/90**；WSL 本轮因 **HCS_E_HYPERV_NOT_INSTALLED** 未执行。B.2 的 WSL **1046 passed / SubAgent 90/90** 是历史记录，227 个 Python 文件仍匹配固定源码，不能宣称 WSL 本轮重新通过。

结论：具备 **本地、未签名预览候选**交付条件；不是正式稳定版。Windows 11/干净虚拟机、跨版本升级、人工桌面/托盘/原生通知、缩放/多屏、真实 Provider 记忆、R5 真实拒绝写入、R4 实网取消/重定向、第三方许可证再分发、未签名分发限制及 WSL 环境恢复后重跑继续待验收。安装复验阶段没有调用计费 Provider，也没有提交/推送、创建 Release 或上传二进制；本次仅正常提交和推送上述验收文档，不创建 Release 或上传二进制。

## R8-B.3 提交前安装复验与版本固定边界（2026-11-30）

用户已完成源码审查。269 个可提交文件与审查 ZIP 的清单及 SHA256 全部一致；main 与 origin/main 均为 R8-A 基线 `112d7b82609b579033593c60e7a92b2266f6869d`，无分叉、暂存内容或进行中的合并。源码审查包 SHA256 为 `6044b64f3105945385d57423dc0a23e451d2045ce3b382c967aae5c1a50fa0fb`。本轮相对已审查版本只补充六份交接文档，没有改动生产代码、测试、锁或构建脚本。

用户确认旧预览产物未对外分发，并明确批准当前 Setup 在新的主机专用目录执行首次安装、fake client 检查、同版本重装及卸载。实际 Setup SHA256 为 `a45049e6ca719183f103b0bf4f49ed3f0681aac85005ff3f4281d1bd894b27cc`，46,373,484 字节。首次安装和重装均退出 0，413 个安装文件逐项匹配 bundle；快捷方式、当前用户卸载登记、缺 Provider 引导及原生 Windows 插件下的离线启动/恢复检查通过。重装前后 **15/15** 文件哈希一致；卸载前后 **18/18** 一致，SQLite integrity_check 均为 ok（含调度锁库），原任务、记忆、通知和会话 ID 保留，没有重复任务。卸载退出 0，程序/安装登记/快捷方式移除，工作区、虚构配置、偏好、日志、成果及安装目录内人为加入的用户文件保留。

测试根为 `%LOCALAPPDATA%\DeskMate-Install-Probe\R8B3-20261130-precommit`，程序子目录 `程序 with spaces` 与 `data` 分离。原始安装日志、逐文件哈希、SQLite 和 ID 记录在忽略目录 `.r1-verification/r8b3/precommit-lifecycle/`。此前 B.1 的安装证据仍绑定旧 `60918936…`；本轮新证据绑定 `a45049e6…`，两者不混用。主机专用目录测试不等于干净虚拟机或人工桌面验收。

本次 Windows 全量离线回归 **1040 passed、6 skipped**，SubAgent **90/90**；227 个 Python 文件编译、帮助及离线通知演示全部退出 0。WSL 本次启动返回 HCS_E_HYPERV_NOT_INSTALLED，未执行测试、未修改系统虚拟化配置。重新核对 B.2 历史 WSL **1046 passed、SubAgent 90/90** 报告，其 227 个 Python 文件与当前源码完全匹配；这仍是历史证据，不是本次重跑。首轮沙箱账户运行 **20 failed、1020 passed、6 skipped**：19 项显式 Git dubious ownership 错误，另 1 项为 worktree 创建失败后会话未建立的断言；正常用户首轮仍为 **2 failed、1038 passed、6 skipped**；进一步定位宿主注入的空 Git 配置值在 Windows 环境恢复后丢失，使 fixture 的 git init 失败。一次性子进程定向复现恢复空值后 Git 失败，隔离 GIT_CONFIG_COUNT 后通过。已清理并记录该轮产生的 19 个临时 worktree/分支，main、源码与暂存区未变。最终 runner 使用仓库外临时 CWD，并仅对测试子进程设置 GIT_CONFIG_COUNT=0，完整回归通过。两份失败报告保留，没有修改测试、时限、跳过条件或全局 Git 配置。

本节记录的是**提交前完成的检查**。用户已授权一次正常提交与 main 快进推送；提交后必须从干净工作区重建，再对新 SHA256 的 Setup 单独授权和复验。最终源码 SHA、remote 核验、source_dirty=false、EXE/ZIP/Setup 哈希及第二轮生命周期结果写入被 Git 忽略的 `dist/DeskMate-0.8.0-preview.1-delivery.json` 和 `.md`，不为了补写二进制哈希再改变源码提交。没有该清单及匹配哈希时，不能用本节推断最终重建包已通过安装复验。

跨版本升级、Windows 11/干净虚拟机、人工桌面/托盘、缩放/多屏、真实 Provider 记忆、R5 真实拒绝、R4 实网取消/重定向、许可证再分发及未签名分发限制继续待验收。只固定预览候选，不创建正式 Release，不上传安装程序。

## R8-B.2 历史产物与提交前复审（2026-11-26）

复审发现设置页示例的 `${OPENAI_API_KEY}` 不符合既有 Provider 环境变量回退契约。先补回归并复现失败，再仅修正为 `api_key: ""` 和相应说明；加载器、权限、Agent/SQLite 核心不变。当前源码与未跟踪新增文件完整进入审查包，详见 [复审报告](deskmate-precommit-review.md)。

本次 Windows 最终全量 **1040 passed/6 skipped/6 warnings，359.74s**，WSL **1046 passed/6 warnings，427.84s**，SubAgent 两平台各 **90/90**。Windows 首轮 20 秒子进程超时、随后三次定向通过及单独全量通过分别保留；没有修改旧测试的断言、时限或跳过条件。详见 [验证记录](verification.md)。

修正后在现有锁定构建环境实际重建，运行命令：

```powershell
& scripts\build_windows.ps1 -Python 'C:\Users\28436\.conda\envs\deskmate-win\python.exe' -Uv 'C:\Users\28436\.local\bin\uv.exe' -SkipSync
& .venv-r8-build\Scripts\python.exe -s -B -X utf8 scripts\verify_windows_bundle.py --bundle dist/DeskMate --platform offscreen --report .r1-verification/r8b2-bundle-offscreen.json
& .venv-r8-build\Scripts\python.exe -s -B -X utf8 scripts\verify_windows_bundle.py --bundle dist/DeskMate --platform windows --report .r1-verification/r8b2-bundle-windows.json
& scripts\build_installer.ps1 -IsccPath "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
Compress-Archive -LiteralPath dist\DeskMate -DestinationPath dist\DeskMate-0.8.0-preview.1-win64.zip -Force
```

`-SkipSync` 仅复用先前锁定的专用环境，仍执行版本/依赖检查、metadata、PyInstaller clean 构建和 bundle 审计；没有升级依赖。PyInstaller 成功，仍有既有 Conda venv 无 conda-meta 和可选 tzdata hidden import 提示；显式原生 DLL/资源检查及两种插件实际运行通过。Inno 7.1.1 编译 **52.765s**，无编译器警告。

以下为 **B.2 当时的产物**，已在 B.3 重建前备份至 `.r1-verification/r8b3/precommit-artifacts/`；当时取代 dist 中同名旧文件；显示版本仍是尚未固定的 `0.8.0-preview.1`，不能把同版本的新哈希当作正式新版本或跨版本升级：

| 文件（均在仓库 dist 下） | 字节数 | SHA256 |
| --- | ---: | --- |
| `DeskMate/DeskMate.exe`（仍需完整 _internal） | 12,636,856 | `bc5a13b3798fe0bbe91397c0159aa3343193b6bed4f91f52d90c22e3899eb7f6` |
| `DeskMate-0.8.0-preview.1-win64.zip` | 62,693,342 | `05c3d00c1cb4bb931f1ea6f1c143f6017c95798234f3a95ca90c7dba9d96f13c` |
| `DeskMate-Setup-0.8.0-preview.1.exe` | 46,373,484 | `a45049e6ca719183f103b0bf4f49ed3f0681aac85005ff3f4281d1bd894b27cc` |

EXE/Setup 均为 **NotSigned**，PE 数字版本 `0.8.0.1`。onedir 共 **413 文件、139,069,334 字节**；ZIP CRC 与逐文件哈希一致。180 项构建输入匹配当前源码，manifest SHA256 `f2788c7814a57182f9e3bf813dd9836411c9f459291afb7fdb4186e9badfb828`。冻结字节码中也确认包含已修正的 Provider 示例，不包含 CLI/TUI 入口模块。

最新 EXE 在仓库外中文/空格路径、隔离 HOME/AppData/TEMP 和纯 Windows PATH 中，offscreen/windows 各完成 create/reopen 两个真实子进程检查；资源、缺 Provider 指引、离线演示、权限/成果、SQLite 和关闭均通过。不计作人工视觉/托盘验收。

**本次未再次安装或卸载新 Setup。** 安装脚本与 B.1 逐字节相同，改动只在 UI 提示载荷；B.1 的 15/18 数据文件保留证据仍绑定下面历史 Setup 的 `60918936…` 哈希，不能移植为新 `a45049e6…` 的安装实测。旧 EXE、ZIP、Setup 和凭据文件已留在 `.r1-verification/r8b2-previous-artifacts/`，历史报告未删除。

最新产物凭据为 `dist/DeskMate-0.8.0-preview.1-checksums.json` 与 `dist/DeskMate-Setup-0.8.0-preview.1-build.json`；本次汇总为 `.r1-verification/r8b2-review-summary.json`。源码审查包只带必要摘要，不带这些大型产物或本机测试目录。源码具备交给用户做最终提交决定的条件；跨版本升级、最新 Setup 生命周期重测和其他发布门槛继续保留。

## R8-B.1 安装包实测（2026-11-25）

本节为历史产物与安装结果；同名 dist 文件已由上节 B.2 刷新，旧文件保留在上述本机归档目录。

本次沿用 R8-B 的 onedir，没有重建 EXE、修改业务核心、升级运行依赖或改动权限策略。实际环境为 Windows 10 Home China 22H2/19045、Python 3.12.7、PySide6 6.8.3、PyInstaller 6.22.3；main/HEAD 与上文一致，暂存区为空，既有 R8-B 修改保留。

### 编译器来源与修正

经用户明确同意，从[官方下载页](https://jrsoftware.org/inno-setup/downloads)指向的 [7.1.1 x64 官方发布资产](https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe)下载。文件 14,336,568 字节，SHA256 `8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0`；按[官方签名核验说明](https://jrsoftware.org/inno-setup/downloads/verify)实测 Authenticode **Valid**，发布者 **Pyrsys B.V.**。

使用 `/CURRENTUSER /VERYSILENT /SUPPRESSMSGBOXES /SP- /NORESTART /NOICONS /TASKS=""` 安装到 `C:\Users\28436\AppData\Local\Programs\Inno Setup 7`。日志确认 `Administrative install mode: No`、HKCU；未添加快捷方式、文件关联或 PATH，未修改 Python 依赖。编译器保留用于后续复建。

最初 PowerShell 下载遇到 TLS EOF，随后使用保留 TLS 验证的 curl 断点续传完成，未执行部分下载文件。原 `build_installer.ps1` 读取 ISCC.exe 的 PE ProductVersion，实值为 `0.0.0.0`，因此首次构建被严格版本检查阻止。最小修正为读取 `ISCC.exe --version`，实值 `7.1.1`；版本要求不变，`.iss` 无需改动。失败和成功日志均保留。

### 实际编译及产物

```powershell
& .\scripts\build_installer.ps1 -IsccPath "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
```

实际 ISCC 参数（由构建脚本传入）：

```text
/DBundleDir=D:\ldj\03\DeskMate-Standalone\dist\DeskMate
/DOutputDir=D:\ldj\03\DeskMate-Standalone\dist
/DIconFile=D:\ldj\03\DeskMate-Standalone\build\windows\metadata\DeskMate.ico
/DDesktopVersion=0.8.0-preview.1
/DWindowsVersion=0.8.0.1
D:\ldj\03\DeskMate-Standalone\packaging\windows\DeskMate.iss
```

成功编译耗时 **49.547 秒**，没有编译器警告。日志 `.r1-verification/r8b1-setup-build.log`。Setup 为有效 Windows GUI PE，包含安装数据 overlay；实际安装成功进一步验证安装器结构和载荷。安装器启动壳为 x86，安装策略和所带 DeskMate 程序为 x64，不能据此把 onedir 误记成 32 位。

| 项目 | 实际值 |
| --- | --- |
| 路径 | `D:\ldj\03\DeskMate-Standalone\dist\DeskMate-Setup-0.8.0-preview.1.exe` |
| 大小 | **46,372,966 字节（约 44.22 MiB）** |
| SHA256 | `60918936e60a12c60890442194b777cdf3e92a8a3f70dd2f4bd6bb7c543cd010` |
| 产品/文本版本 | DeskMate（桌伴） / `0.8.0-preview.1`；数字版本 `0.8.0.1` |
| 签名 | **NotSigned**；官方编译器的签名不代表生成的 DeskMate 安装包已签名 |

脚本复审：`PrivilegesRequired=lowest`；默认 `%LOCALAPPDATA%\Programs\DeskMate`；完整递归包含 onedir/`_internal`；快捷方式无隐式工作区参数，冻结入口先选择工作区；安装后启动默认未勾选且静默安装不启动。无 InstallDelete、UninstallDelete、Registry、Code 数据操作段，无通配符清理数据库、工作区迁移、真实配置/密钥打包或自动模型调用。安装器不会强杀正在运行的应用，使用前须明确退出。自定义安装目录仍应选择专用程序目录，不能把资料目录当作安装目录。

### 安装生命周期与数据证据

用户确认现有 VMware 不是测试机，并单独批准整组主机测试。执行前确认 DeskMate 安装登记、默认安装/偏好目录及同名快捷方式不存在。测试根为 `C:\Users\28436\AppData\Local\DeskMate-Install-Probe\R8B1-20261125`，程序为其 `程序 with spaces` 子目录，数据为 `data`；未使用真实工作区或 Provider。

首次/重装参数均为 `/VERYSILENT /SUPPRESSMSGBOXES /SP- /NORESTART /TASKS=desktopicon /DIR="<上述程序目录>" /LOG="<对应日志>"`。卸载使用该目录登记的 `unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="<卸载日志>"`，先核对解析后的目标仍在测试根内、目录非链接、注册表安装位置和卸载程序完全匹配。

| 场景 | 本次结果与边界 |
| --- | --- |
| 首次安装 | 退出 0，非管理员/HKCU；413 个程序文件逐一与已审计 bundle 哈希相同，未自动启动 |
| 快捷方式/登记 | 开始菜单 `DeskMate\DeskMate.lnk` 和 `D:\Desktop\DeskMate.lnk` 的目标、工作目录和空参数均正确；HKCU 固定 AppId 下版本/目录/卸载命令正确。未把结构检查说成人工点击验收 |
| 安装后的独立运行 | 直接运行安装的 EXE，PATH 仅 Windows/Windows System32，HOME/AppData/TEMP 隔离；Python DLL、Qt、certifi/likecc 均来自安装目录；原生 windows 插件、资源、默认选择器、无 Provider、离线演示、权限/成果、SQLite、线程/客户端关闭均通过 |
| 同版本重装 | 退出 0；再次启动之前，**15 个数据文件无新增、删除或哈希变化**；重启读取原 ID，任务数仍 1、记忆数仍 1、通知数仍 3，无重复任务 |
| 跨版本升级 | **未验证**：只有 `0.8.0-preview.1` 一个真实安装版本，不伪造前一版本 |
| 卸载 | 退出 0；程序/`_internal`/卸载器、开始菜单、桌面快捷方式和卸载登记移除；**18 个数据文件无新增、删除或哈希变化**，SQLite integrity=ok |
| 文件所有权 | 人为加入安装目录的 `user-kept-note.txt` 仍保留，说明未递归删除整个目录；测试根和虚构数据保留供复审。真实 `%LOCALAPPDATA%\DeskMate` 测试前后均不存在 |

工作区为 `<测试根>\data\probe 工作区\workspace`。测试任务 ID `032be030541c484aa657bce24bf4c441`，confirmed 偏好“虚构偏好：周报先列行动项” ID `72f2fe658fbb47538f3481a57255a672` / revision 2，提醒通知 ID `ae9f69e472744da88ef01c3c184eb039`，原会话 `session_20261125_215858_808g`。其他通知来自离线权限流程；重启新增一个空会话属于应用正常行为，所以卸载前重新采集基线。

| 卸载后保留内容 | SHA256（创建后至卸载后均未变化） |
| --- | --- |
| `.likecc/schedules.sqlite3`，61,440 字节 | `1b7037a81dbd6e3779379b5910b014b667fc2fe979cce832db8207dfcd80e1b2` |
| `.likecc/memories.sqlite3`，36,864 字节 | `2e1984984ded8f0c3f7a78c6bf2a81e4817097cc838a7b4ebd4254d7c3d8db28` |
| 原会话 `.jsonl`，7,852 字节 | `8dde3eee6db20e506ceaf0b1bef6fd8aff4d900f525720c70968db39bbb2b632` |
| `outputs/bundle.md`，122 字节 | `6b3b13e9ae8fb0ea5c7e9e7b038f4cf0f9a97ed18aced06b37b11743abe9e9a5` |

全部配置、偏好、日志及文件清单见 `.r1-verification/r8b1-{installed-create,after-reinstall,installed-reopen,before-uninstall,after-uninstall,data-evidence}.json`；三阶段安装日志为 `r8b1-{first-install,reinstall,uninstall}.log`，登记/快捷方式证据为相同前缀 JSON。数据核验工具是 `scripts/verify_windows_installation.py`，仅接受新建/自有标记的数据根，不执行安装、注册表修改或删除操作。

本次相关自动回归：Windows **22 passed / 40.19s**，WSL **22 passed / 23.23s**。修改限于编译器版本识别和独立核验工具，因此按影响范围执行上述相关回归；R8-B 的 Windows 1037/6 skipped、WSL 1043 和 SubAgent 各 90/90 是历史全量证据，没有冒充本次重跑。

最终复核通过：227 个 Python 文件 AST 语法检查、两个 PowerShell 构建脚本解析、180 项冻结构建输入与源码逐一匹配、413 个 ZIP/bundle 文件匹配及 ZIP CRC 检查、Git diff --check 与空暂存区检查。Setup 独立构建凭据（编译器版本、实际脚本/图标输入 SHA256、Setup 属性与哈希）为 `dist/DeskMate-Setup-0.8.0-preview.1-build.json`；其审计副本和主机清理结果分别为 `.r1-verification/r8b1-final-audit.json`、`r8b1-final-host.json`。测试结束无 DeskMate 进程或安装登记残留，编译器与虚构测试数据按约定保留。

结论：具备交给源码审查的**本地预览候选**条件。跨版本升级、人工桌面/向导/托盘/原生通知、125%/150%/多显示器、真实 Provider 记忆质量、R5 真实拒绝写入、R4 实网取消/重定向、Windows 11/干净 VM、许可证再分发复核和未签名分发限制继续见[清单](deskmate-release-checklist.md)。没有暂存、提交、推送、版本固定或创建 Release。

## 构建依赖与资源

Windows 10 19045、x64、CPython 3.12.7，PySide6/Essentials/Addons/shiboken6 6.8.3。`uv 0.11.8` 从未改变的 `uv.lock` 安装运行依赖到 `.venv-r8-build`；PyInstaller 6.22.3、hooks-contrib 2026.10、altgraph 0.17.5、pefile 2024.8.26、pywin32-ctypes 0.2.3、setuptools 84.2.1、packaging 26.2 另由带 SHA256 的 `packaging/windows/requirements-build.txt` 固定。

构建配置使用 [PyInstaller onedir](https://pyinstaller.org/en/stable/operating-mode.html) 与 windowed bootloader，不弹出控制台；[冻结资源路径](https://pyinstaller.org/en/stable/runtime-information.html) 只用于程序资源，工作区继续由用户选择。保留 Qt Core/Gui/Widgets/Network 及平台插件、certifi CA、模型 SDK 和 MCP 所需导入；排除 pytest、项目测试、Tk 和 Qt WebEngine。没有将整个 PySide6 Addons 目录盲目收集。

`importlib.resources` 所需 Agent Markdown、Skill Markdown/tool.json、Textual 样式和公开配置模板显式包含。Skill 的 `references/parse_resume.py` 用文件位置动态导入，作为独立资源带入。正常 CLI/TUI 和业务实现未复制到另一套运行逻辑。只带可移植的 likecc 元数据，不带 editable 安装中的源码/缓存位置记录。

首轮实际 EXE 在清空 Conda PATH 后报 `ImportError`。构建日志明确缺少 `_ctypes.pyd` 的 `ffi.dll` 与 `_sqlite3.pyd` 的 `sqlite3.dll`；原因是基于 Conda 的 venv 没有 conda-meta，自动 DLL 发现未收集它们。spec 显式从所选解释器带入这两项，记录哈希并做 bundle 审计，修复后的独立 EXE 检查通过。没有修改 ctypes、SQLite 或业务核心。

Python 和 wheel 许可证随包保存；Conda 解释器的 Python/libffi/OpenSSL/SQLite/bzip2/xz/zlib 原生依赖许可证从匹配的包缓存收集，缺失时构建停止。`build-info.json` 记录对应版本/build；正式发布前仍需复核第三方再分发材料。

## 原生 Windows 构建

在独立仓库根目录运行，路径可改为自己的已安装解释器和 uv。脚本不会升级现有 Conda 环境。

```powershell
& .\scripts\build_windows.ps1 `
  -Python C:\Users\28436\.conda\envs\deskmate-win\python.exe `
  -Uv C:\Users\28436\.local\bin\uv.exe
```

脚本检查工具版本 → `uv sync --locked --extra desktop --no-dev` → 在独立环境安装带哈希的构建锁 → `uv pip check` → 生成版本/图标/输入清单/许可证 → `PyInstaller --noconfirm --clean` → PE、资源和内容审计。uv/PyInstaller 缓存均定向到仓库 build 下；`-SkipSync` 只供已经按上述步骤准备好的环境调试，正式复建使用完整命令。输出 `dist/DeskMate/DeskMate.exe` 与 `_internal`，都被 Git 忽略。

固定版本、运行锁和输入清单提供可复建过程，**未证明不同主机逐字节一致**：解释器原生 DLL、Windows 字体生成的图标、构建路径与工具生成元数据都可能影响二进制。包内 `distribution/source-manifest.json` 覆盖应用源码和实际 EXE 构建输入；本轮后续文档、测试及安装器脚本不是 EXE 运行源码。SHA256 用于识别实际交付文件。

## 独立 EXE 检查

```powershell
& .venv-r8-build\Scripts\python.exe -s -B -X utf8 scripts\verify_windows_bundle.py `
  --bundle dist\DeskMate --report .r1-verification\r8b-bundle-delivery-offscreen.json
& .venv-r8-build\Scripts\python.exe -s -B -X utf8 scripts\verify_windows_bundle.py `
  --bundle dist\DeskMate --platform windows --report .r1-verification\r8b-bundle-delivery-windows.json
```

验证器复制完整程序到仓库之外的临时目录，程序/工作区路径含中文和空格，清除 Python/Conda/Qt/代理/凭据环境，只保留 Windows 必需变量和隔离 HOME/AppData/TEMP。实际 EXE 创建与重启分为两个进程；检查 Python DLL 和应用资源从 bundle 加载、动态 Skill、证书、真实 Qt 五页、缺配置指引、默认选择器和正常 `--demo` 入口、允许/拒绝、真实 Markdown 回读、预览不调模型、SQLite 和退出清理。网络 guard 只放行 asyncio 内部 socketpair。

`--offline-check <空目录> --phase create` 是显式工程诊断模式，第二次用 `--phase reopen`；仅接受空目录或自身标记过的目录，fake client 不读取个人配置。它不改变普通启动策略，也不接收外部脚本执行。正常 UI 不自动运行这些探针。测试数据保留在报告指向的临时目录，不装入发布包。

`offscreen` 为自动回归；`windows` 为原生插件创建窗口和操作控件的自动检查。两者均不能代替用户对外观、托盘、原生通知或缩放的实际验收。

## 安装器构建说明

安装脚本面向官方稳定版 [Inno Setup 7.1.1 x64](https://jrsoftware.org/inno-setup/downloads)，不下载或安装编译器、不修改系统配置。具备该工具后运行：

```powershell
& .\scripts\build_installer.ps1 -IsccPath 'C:\Path\Inno Setup 7\ISCC.exe'
```

脚本核对编译器版本并审计已有 bundle，从包内 identity 读取版本，生成 `dist/DeskMate-Setup-0.8.0-preview.1.exe`。采用 [`PrivilegesRequired=lowest`](https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm)，安装至当前用户 `%LOCALAPPDATA%\Programs\DeskMate`；开始菜单、可选桌面快捷方式、固定 AppId 和卸载入口均已定义。目标 x64 Windows 10 19045 及以上，ARM64 排除；Windows 11 只是允许安装，尚无实际兼容验收。

文件属性的数字版本和[文本产品版本](https://jrsoftware.org/inno-setup/documentation/topic_setup_versioninfoproducttextversion.htm)分别写入对应字段。脚本没有签名配置、数据迁移、InstallDelete/UninstallDelete；不会为清理旧程序文件递归删除工作区。关闭窗口可能仅隐藏到托盘，安装或卸载前应明确退出。旧版本遗留程序文件的清理与真正跨版本升级仍须在隔离安装环境中验证。

R8-B 阶段仅完成 PowerShell 解析和缺编译器失败路径检查；R8-B.1 的实际编译、首次安装/重装/卸载及数据保留证据见本页首节，跨版本升级继续待验证。

## R8-B 历史交付实测（2026-11-25）

最终 onedir 为 **413 个文件、139,069,306 字节（约 132.63 MiB）**。以下均为实际存在的本地产物，不是 GitHub 下载地址；R8-B 当时尚无 Setup，R8-B.1 已另行构建。EXE 的 Authenticode 状态实测 `NotSigned`。

| 产物 | 完整路径 | 字节数 | SHA256 |
| --- | --- | ---: | --- |
| EXE（需旁边的 _internal） | `D:\ldj\03\DeskMate-Standalone\dist\DeskMate\DeskMate.exe` | 12,636,828 | `43d76c4a8fdda8dd006c51d284230eedb9cd26324bbdbbeae9d96c5124bf594f` |
| 完整独立版 ZIP | `D:\ldj\03\DeskMate-Standalone\dist\DeskMate-0.8.0-preview.1-win64.zip` | 62,692,631 | `84e90924896ae445539979b3b0e7f9a164b0baf5dc5768956c6f7c1505aee041` |
| 校验记录 | `D:\ldj\03\DeskMate-Standalone\dist\DeskMate-0.8.0-preview.1-checksums.json` | 记录上述产物及审计字段 | 以记录内的 EXE/ZIP SHA256 为准 |

ZIP 当时经 CRC 检查及逐文件 SHA256 比对，413 个文件与最终 bundle 完全一致。包内 **180 项构建输入**逐项匹配当时工作区，其清单 SHA256 为 `4199ea6829d1c49f3e1eb5a8ac95724c287eb6ea5d71b38c1f04a6da39f958ef`。当时两平台 **225 个 Python 文件**的回归 manifest 相同且匹配该轮源码，规范化清单 SHA256 为 `9043d0ca64f15e8778849d7689eb26613b03975709000f807dcc79aa7449edf2`；B.2 新清单另行记录。

完整构建运行过 `scripts/build_windows.ps1`；同步探针修复和构建缓存隔离收尾后，最终使用同一锁定环境重新生成 metadata 并增量重建，PyInstaller 的 Analysis/PYZ/EXE/COLLECT 变化记录保留在 `r8b-build-verified.log`、`r8b-build-delivery.log`。最终执行命令：

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:PYTHONUTF8 = '1'
$env:PYINSTALLER_CONFIG_DIR = "$PWD\build\pyinstaller-cache"
& .venv-r8-build\Scripts\python.exe -s -B scripts\prepare_windows_build.py
& .venv-r8-build\Scripts\python.exe -s -B -m PyInstaller --noconfirm --distpath dist --workpath build/windows/pyinstaller packaging/windows/DeskMate.spec
# 再执行上节 offscreen / windows 两条验证命令，然后生成完整压缩包：
Compress-Archive -LiteralPath dist\DeskMate -DestinationPath dist\DeskMate-0.8.0-preview.1-win64.zip -Force
```

构建日志仍有“Conda venv 不含 conda-meta”的提示，以及可选 tzdata hidden import 未找到；最终没有未解决的原生 DLL 查找警告。应用原有时区范围只有内置的 Asia/Shanghai 和 UTC，不使用 tzdata。warn-DeskMate.txt 还列出 POSIX、类型检查和可选扩展导入；未把静态警告全部等同于运行失败，也未把离线通过扩大为所有可选 MCP/真实 Provider 场景已验收。

| 最终检查 | 结果 |
| --- | --- |
| Windows 源码全量 | **1037 passed、6 skipped、6 条既有 Qt 警告，305.52s** |
| WSL 源码全量 | **1043 passed、0 skipped、6 条既有 Qt 警告，244.67s** |
| 独立 SubAgent | **两平台各 90/90** |
| 编译、三个帮助入口、通知离线准备/推进 | 两平台各 **225 文件**编译通过，全部子命令退出 0 |
| 原始运行环境与独立构建环境依赖 | pip/uv pip check 通过；原 uv.lock 的 58 包检查通过 |
| 最终 EXE offscreen / windows | 两平台插件的 create/reopen 均通过；本轮 4 个独立 EXE 子进程，不算人工视觉通过 |
| 内容与源码审计 | ZIP/bundle 一致、构建输入与双平台源码 manifest 一致、暂存区为空、Git 空白检查通过 |
| Setup / 实际安装、升级、卸载 | **未执行：缺编译器** |

最终证据在已忽略的 `.r1-verification/r8b-bundle-delivery-{offscreen,windows}.json/log`、`r8b-delivery-audit.json` 与 `r8-{win,wsl}-r8b-verified-*`。首次失败和探针同步修正保留在 [verification.md](verification.md)，没有掩盖失败或扩大超时。

以上是 R8-B 当时的结论与证据；本页首节 R8-B.1 已补充 Setup 和安装生命周期检查。剩余跨版本升级、人工/真实环境及签名分发门槛仍未完成。全部修改保持本地未提交状态，不创建 GitHub Release。
