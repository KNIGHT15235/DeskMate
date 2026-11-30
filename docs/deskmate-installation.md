# DeskMate 安装与使用（0.8.0-preview.1）

DeskMate（桌伴）把资料整理、个人提醒、任务历史、需确认的记忆和通知放在一个 PySide6 桌面中，也保留源码 CLI/TUI。当前是本地预览交付，不是正式 1.0；没有公开 GitHub Release。

## 当前可用形式

Windows x64 独立版已实际构建，包含 Python 3.12.7 和 PySide6 6.8.3。验证主机为 Windows 10 22H2 / 19045；Windows 11、其他 Windows 10 构建、ARM64、干净虚拟机均没有本轮验收结果。WSL 的源码回归不能代替 Windows 二进制验证。

EXE/Setup 是 windowed 桌面发行物，不提供冻结的 CLI/TUI 命令。`likecc`、`python -m likecc` 和 `-p` 非交互终端入口属于源码安装；本次双平台全量回归检查的是这些源码入口的兼容性，不能写成安装包已提供 CLI/TUI。DeskMate.exe 支持的是桌面参数，例如 `--demo` 和 `--work-dir`。

R8-B.1 已使用 Inno Setup 7.1.1 x64 编译 `DeskMate-Setup-0.8.0-preview.1.exe`。用户授权后，在主机专用目录实际完成首次安装、同版本重装、卸载和数据保留检查。安装后的程序以隔离配置和 fake client 运行；这不是干净系统、跨版本升级或人工视觉验收。[产物、SHA256 与测试边界](deskmate-release.md)。

R8-B.2 修正设置页配置示例后重新构建的 Setup（`a45049e6…894b27cc`）已在 R8-B.3 单独完成首次安装、同版本重装、卸载及 15/18 文件数据保留复验。源码固定后还须重新构建并对新 Setup 单独复验；最终交付以随包 `DeskMate-0.8.0-preview.1-delivery.json` 中的源码 SHA、产物哈希和对应安装记录为准。历史同版本产物不能共用安装验收结论。

## 使用独立版

1. 完整解压 `DeskMate-0.8.0-preview.1-win64.zip` 到个人可写程序目录。不要只复制 `DeskMate.exe`，旁边的 `_internal` 也是程序的一部分。
2. 双击 `DeskMate.exe`。默认启动会显示工作区选择页：选择已有目录，或填写完整路径后点击“创建并打开”。每次启动会预填有效的最近工作区，由你确认后打开。
3. 初次体验可选择“离线演示（不连接模型）”。其中写入仍需允许，拒绝不会生成文件；演示数据在退出时清理。

PowerShell 中也可从任意目录使用完整 EXE 路径：

```powershell
& 'D:\Apps\DeskMate\DeskMate.exe' --demo
& 'D:\Apps\DeskMate\DeskMate.exe' --work-dir 'D:\Documents\我的工作区'
```

显式 `--work-dir` 继续遵守原语义（包括相对路径）；请选择个人资料目录。默认选择器拒绝盘符根、Windows、Program Files 和程序资源目录，解析目录链接后再检查；不会通过改变进程当前目录来修复工作区。源码模式未指定工作区时仍使用当前目录。

## 配置 Provider

没有配置时，主窗口会显示配置指引，并提供离线演示入口，不会静默退出。打开设置页中的“首次使用：配置模型与 API Key”。公开模板位于独立版 `_internal\distribution\config.example.yaml`，源码版为 `examples/config.example.yaml`。

将模板复制为所选工作区的 `.likecc/config.yaml`，填写实际服务地址、模型名和协议；支持 `anthropic`、`openai`、`openai-compat`。建议让 `api_key` 保持空字符串：OpenAI 两种协议读取 `OPENAI_API_KEY`，Anthropic 读取 `ANTHROPIC_API_KEY`。从设置了变量的 PowerShell 启动 EXE，该进程才会继承当前会话变量。

```powershell
$env:OPENAI_API_KEY = 'YOUR_API_KEY'
& 'D:\Apps\DeskMate\DeskMate.exe' --work-dir 'D:\Documents\我的工作区'
```

也可以使用已有用户级 `~/.likecc/config.yaml`；优先级继续为用户配置 → 工作区 `config.yaml` → 工作区 `config.local.yaml`，逐字段覆盖。配置文件修改后重新打开工作区；如果新设置了环境变量，需要退出应用，再从已设置变量的终端重新启动，现有进程不会自动继承其他终端的新变量。程序不写入真实凭据模板、不自动测试连接、不自动创建有真实授权的周期任务；真实请求由用户主动发起。主动打开一个已有工作区仍会恢复原调度状态，沿用既有授权契约。

## 程序与数据位置

| 内容 | 位置 | 更新或卸载行为 |
| --- | --- | --- |
| 独立程序 | 解压目录中的 EXE 与 `_internal` | 完全退出后替换整个程序目录 |
| 默认每用户安装目录 | `%LOCALAPPDATA%\Programs\DeskMate` | 安装器管理自身登记的程序文件；无需默认管理员权限 |
| 最近工作区 | `%LOCALAPPDATA%\DeskMate\preferences.json` | 原子替换，只保存 schema 和路径；无效记录不自动打开，卸载保留 |
| 轮转诊断日志 | `%LOCALAPPDATA%\DeskMate\logs\desktop.log` | 单文件上限 512 KiB、2 份备份；卸载保留 |
| 任务与通知 | `<工作区>\.likecc\schedules.sqlite3` 及原锁文件 | 不迁移、不覆盖、不删除 |
| 确认记忆 | `<工作区>\.likecc\memories.sqlite3` | 不迁移、不覆盖、不删除 |
| 会话、配置和其他工作区数据 | `<工作区>\.likecc\sessions\`、配置及其他既有目录 | 原路径和格式保持 |
| Markdown 成果 | 用户选择的工作区内路径 | 不随程序卸载删除 |
| 开发构建临时目录 | 仓库 `build/`、`.venv-r8-build/`、`dist/` | Git 忽略，不是个人数据目录 |

启动异常提示会指向本地日志。启动异常日志只记异常类型和栈位置，不记异常正文、源码行或局部变量；日志仍可能含文件路径或 Qt 诊断。分享前请检查脱敏，不要把个人工作区、凭据或日志作为发布附件。

## 安装与卸载

安装器名称为 `DeskMate-Setup-0.8.0-preview.1.exe`，创建当前用户的开始菜单入口，桌面快捷方式可选，安装结束的启动选项默认不勾选。选择专用程序目录，把工作区保存在安装目录之外；不要把现有资料目录指定为程序目录。升级或卸载前，从 DeskMate 的“退出应用”真正结束后台线程；仅关闭窗口可能是隐藏到托盘。安装器不会强杀运行中的程序。

安装版通过 Windows“应用和功能”或安装目录内的卸载程序卸载；脚本不包含工作区迁移、递归清理用户数据或 `UninstallDelete`。独立版完全退出后只需删除解压程序目录。保留个人资料时不要删除工作区或 `%LOCALAPPDATA%\DeskMate`；长期记忆、历史和成果不在安装目录中。

本次实际测试目录为 `%LOCALAPPDATA%\DeskMate-Install-Probe\R8B1-20261125`：程序放在 `程序 with spaces`，虚构工作区、偏好和日志放在 `data`。重装前后 15 个数据文件、卸载前后 18 个数据文件的 SHA256 均一致，任务/记忆/通知/原会话和成果可读取。程序、开始菜单/桌面快捷方式及卸载登记已删除；测试数据和一个故意加入安装目录的用户文件保留。真实 `%LOCALAPPDATA%\DeskMate` 在测试前后均不存在，没有用真实用户数据库做破坏性测试。

首次安装使用了自定义测试路径；默认路径的合理性来自脚本复审，安装向导逐屏操作、快捷方式人工点击和 Windows“应用和功能”入口仍未人工验收。同版本重装通过不代表跨版本升级通过；升级仍需另一个真实安装版本。

## 功能与验收边界

已有五页导航、一次性/每周提醒与任务、权限卡片、来源记录、成果只读预览、记忆修改删除、通知延后/免打扰/去重。桌面默认关闭 Skills/MCP/Hooks/摘要，需显式启用；外部 MCP 命令仍需用户提供相应外部程序。内部 Python 包仍叫 `likecc 0.2.0`。

尚无开机自启、系统服务、应用完全退出后的唤醒、跨机器同步、应用退出后的草稿持久化或自动更新。程序未签名，不能称为获得 Windows 信任；SmartScreen 的真实行为留待发布前测试。自动化检查、历史人工反馈和剩余工作分别见[验证记录](verification.md)、[UX 指南](deskmate-ux-guide.md)和[发布前清单](deskmate-release-checklist.md)。
