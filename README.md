# 黑潮行动 · OPERATION BLACKTIDE

一款可以在俯视和第一人称之间切换的 Unity 战术射击游戏。你可以在靶场练习压枪，在琥珀集市熟悉三条进攻路线，或组队打 5v5 爆破。

[快速开始](#快速开始) · [地图与玩法](#地图与玩法) · [大厅与助手](#大厅与助手) · [从旧版本升级](#从旧版本升级) · [开发与构建](#开发与构建) · [文档导航](#文档导航)

![黑潮行动「裂彩特勤」登录与加载原画](Assets/Resources/UI/Prism/StrikeTeam.png)

仓库名为 `CrossFire2048`，Unity 产品名为 `Operation Blacktide`。仓库提供源码和导入后的游戏资源。当前联机服务绑定本机回环地址，适合在同一台 Windows 电脑上多开客户端。

## 快速开始

### 准备工程

准备 Windows x64、Git、[Git LFS](https://git-lfs.com/)、**Unity 2022.3.47f1c1** 和 **.NET 8 SDK**。请按 [ProjectVersion.txt](ProjectSettings/ProjectVersion.txt) 选择带 `c1` 后缀的编辑器。启动面板和账号服依赖 .NET SDK。只用 Unity 查看场景时，无需开服或安装 AI 模型。

```powershell
git lfs install
git clone https://github.com/guzeming/CrossFire2048.git
cd CrossFire2048
git lfs pull
git lfs fsck
```

下文命令均从仓库根目录执行。首次导入需要联网恢复 Unity 包并生成 `Library/`。先确认 LFS 检查通过，再打开工程，避免 Unity 把模型或贴图的指针文件当成资源导入。

### 游戏启动面板

1. 双击根目录的 [游戏启动面板.bat](游戏启动面板.bat)。面板首次启动会自动编译。找不到编辑器时，到「路径与目录」选择对应版本的 `Unity.exe`。
2. **想玩爆破模式**，先在「构建与检查」选择「构建爆破战斗服」，点击「运行所选工具」。只玩训练场或联机测试场可跳过这一步。
3. 在「游戏与服务」点击 **开服并启动游戏**。面板会先构建缺失的 Windows 客户端和普通战斗服，再启动账号服、两张地图的联机测试场和游戏客户端。
4. 首次使用请先注册，再登录。账号可用 3–16 位英文字母、数字或下划线，密码长度为 6–32 位。在大厅右下角选择模式与地图，点击「完成」，再开始游戏。

服务已运行时，可以直接点「启动游戏」。同机联机时，点「再开一个客户端」，用另一个账号登录。要进入同一测试场，两个客户端都只勾选同一张地图。关闭面板后服务会继续运行，需要关服时点「停止服务器」。

### 用 Unity 编辑器开发

用 Unity Hub 添加仓库根目录，保留 `Assets/`、`Packages/` 和 `ProjectSettings/` 三个目录。`Packages/` 内含项目直接引用的 LiteNetLib 源码。

| 想做什么 | 打开哪个场景 | 需要哪些服务 |
| --- | --- | --- |
| 直接查看地图或练习射击 | [AmberSouk.unity](Assets/Scenes/AmberSouk.unity) 或 [FiringRange.unity](Assets/Scenes/FiringRange.unity) | 查看场景无需开服，点 Play 可用默认配装练习 |
| 从登录页进入大厅和训练场 | [SampleScene.unity](Assets/Scenes/SampleScene.unity) | 先启动账号服，再点击 Play 注册或登录 |
| 从编辑器进入联机测试场或爆破 | [SampleScene.unity](Assets/Scenes/SampleScene.unity) | 用面板「启动服务器」，爆破另需提前构建爆破战斗服 |

只启动账号服时，可以用下面的命令与启动面板共用 `data/accounts.json`。如果面板已开服，跳过这一步。

```powershell
dotnet build GServer/OperationBlacktide.Server -c Release
dotnet .\GServer\OperationBlacktide.Server\bin\Release\net8.0\OperationBlacktide.Server.dll --port 7777 --accounts .\data\accounts.json
```

## 地图与玩法

| [琥珀集市 · Amber Souk](GTools/Maps/AmberSouk/README.md) | [测试-靶场 · Firing Range](Assets/Scenes/FiringRange.unity) |
| --- | --- |
| ![琥珀集市 B 内院的条纹布摊和下包圈](Assets/Resources/UI/MapPreviews/AmberSouk.png) | ![测试靶场中由近及远的五个标靶](Assets/Resources/UI/MapPreviews/FiringRange.png) |
| 默认地图。西路码头长街适合远距离交火，中路井庭便于转点，东路布摊通往 B 内院。 | 开阔平地上有五个错落的双面靶，适合对比两种视角、点射和连续射击。 |
| `amber-souk-v1` · 联机测试场 UDP `7778` | `firing-range-v1` · 联机测试场 UDP `7779` |

上图取自游戏的选图预览。琥珀集市的黄绿色草丛可以穿行并隐藏身形，子弹仍能穿过。带石座的深色绿篱是实体掩体。

| 模式 | 玩法 | 选图规则 |
| --- | --- | --- |
| 训练场 | 本地练习枪械、近战和投掷物，备用弹药与投掷物无限补给 | 单选固定地图，双选由客户端随机决定 |
| 联机测试场 | 每图最多 8 个席位，统一步枪、有限弹药、自动重生。默认最多补入 7 名人机 | 账号服按每次入场请求选图，双选时两人可能进入不同地图 |
| 5v5 爆破 | 支持组队匹配、公开或私密房间、购买、安装和拆除 C4、断线重连 | 匹配取各队所选地图的交集，房间采用房主选择，开局后固定 |

**单人体验爆破**可以在匹配面板开启「允许 AI 补齐」。排队满 30 秒后，服务端会用 AI 补足双方各 5 人。启动战斗进程和加载地图另需时间。

训练时用 `WASD` 移动、`Shift` 冲刺、`Space` 跳跃，左键开火、`R` 换弹、`P` 切换视角、`Esc` 打开菜单。爆破购买阶段按 `B` 打开商店，在目标位置按住 `E` 交互。详见[操作与战斗表现](spec/gameplay-guide.md#训练场与战斗表现)和[爆破规则](spec/demolition-mode.md)。

## 大厅与助手

- **角色与装备**　按 `Q` / `E` 在大厅、选角、装备和生涯间切换。破浪、青瓷、折光、赤隼和夜弦都有 CT 与 T 版本。两阵营的配装按账号分别保存在本机。从大厅进入训练场会沿用当前阵营、角色和主步枪。[查看角色立绘](Assets/Resources/UI/Prism/Roster.png)
- **文字聊天**　按 `Enter` 展开聊天或发送，按 `Esc` 收起。世界、组队和私聊由账号服转发。私聊需要填写对方完整登录账号，对方须在线。
- **AI · niko**　启用后，在 AI 频道输入文字，或在大厅按 `T` 说话。助手在本机回答武器参数、当前配装和队伍状态等问题。文字对话无需麦克风，默认不播放语音。

niko 默认关闭。仓库包含安装器和组件清单，[下载地址](Assets/Resources/Config/OptionalContentSource.json)尚未配置，新环境会显示「尚未发布」。开发机可按[安装与启用](spec/ai-assistant.md#安装与启用)准备本地模型。未安装助手也能使用其他聊天频道和三种玩法。

## 从旧版本升级

保存本地修改，关闭游戏和 Unity，停止旧服务。在没有本地分叉的情况下，执行以下命令更新 `main`。

```powershell
git switch main
git pull --ff-only origin main
git lfs pull
git lfs fsck
```

**更新后仍看到小镇或沙二？** 启动面板会复用已有的可执行文件。请在「构建与检查」分别重建游戏客户端、无窗口战斗服和爆破战斗服，再点「开服并启动游戏」。服务脚本会编译账号服。

- [地图注册表](Assets/Scripts/GShare/Runtime/Battle/MapCatalog.cs)仅保留琥珀集市和测试-靶场。旧偏好中的 Inferno 和 DustII 会映射到琥珀集市，其他有效选择会保留。靶场默认端口已从 UDP `7780` 调整到 `7779`。
- 装备目录及大厅 M4A1-S 共 107 张 4K 贴图已缩为 2K，资源 GUID 保持不变。旧地图和 4K 原图保留在维护者本地归档中，当前版本无需这些文件。
- 以 [提交 `e11cfbb`](https://github.com/guzeming/CrossFire2048/commit/e11cfbb70b9102d5034d45f4cf810a4e61822d94) 为基准，完成 LFS 检出后的项目文件合计约 **1.31 GiB**。这个数值不含 `.git/`、Unity 缓存、构建产物和可选助手模型。实际磁盘占用会更大，旧提交仍保留历史资源。

## 开发与构建

### 架构设计

```mermaid
flowchart LR
    Client["Unity 客户端"] -->|"TCP 7777 · 登录、聊天、组队"| Lobby[".NET 8 账号与大厅"]
    Client -->|"UDP 7778 / 7779"| Arena["联机测试场 · 每图一个进程"]
    Lobby -->|"按局启动并分配端口"| Match["5v5 爆破战斗服"]
    Client -->|"UDP 动态端口"| Match
```

客户端使用 URP 14.0.11 和 UGUI。训练在本机运行。联机时，账号服签发入场票据，客户端通过 LiteNetLib 连接战斗服。联机测试场每秒模拟 60 次、发送 20 次快照，客户端预测自身移动并校正，服务端裁决命中和伤害。投掷物同步和服务器视野裁剪仍有待完善，详见[当前实现与边界](spec/gameplay-guide.md#当前实现与边界)。

| 模块 | 职责 |
| --- | --- |
| [GClient](Assets/Scripts/GClient/Runtime) | 登录、大厅、装备、聊天、镜头、战斗表现和 HUD |
| [GShare](Assets/Scripts/GShare/Runtime) | 不依赖 Unity 的 C# 规则、武器状态、地图注册表和通信协议 |
| [GSimulation](Assets/Scripts/GSimulation/Runtime) | 角色运动、碰撞、草丛和地图配置 |
| [GBattleServer](Assets/Scripts/GBattleServer/Runtime) | Unity 战斗进程、人机和爆破对局 |
| [GServer](GServer/OperationBlacktide.Server) | 账号、聊天路由、队伍、匹配、房间和对局进程分配 |
| [Editor](Assets/Scripts/Editor) 与 [GTools](GTools) | 资源导入、场景生成、构建、启动面板和开发工具 |

### 命令行构建

先关闭正在使用目标文件的游戏和服务。按需执行下列命令。非默认安装路径可在构建命令末尾加 `-UnityPath "完整的 Unity.exe 路径"`。

```powershell
# Windows 客户端
powershell -NoProfile -ExecutionPolicy Bypass -File .\GTools\build-battle.ps1 -Target Client

# 常驻联机测试场
powershell -NoProfile -ExecutionPolicy Bypass -File .\GTools\build-battle.ps1 -Target Server

# 由账号服按局启动的爆破进程
powershell -NoProfile -ExecutionPolicy Bypass -File .\GTools\build-battle.ps1 -Target Demolition
```

[构建脚本](GTools/build-battle.ps1)在 `.build-check/` 内同步独立 Unity 工程，输出到 `Builds/Client/`、`Builds/BattleServer/` 和 `Builds/DemolitionServer/`。构建会把生成的场景、导航、雷达和部分预制体同步回 `Assets/`，提交前请检查差异。只有 `-Target Dedicated` 需要额外安装对应版本的 Dedicated Server 模块。

- [start-local-server.bat](GTools/start-local-server.bat) 启动账号服、两个联机测试场和日志查看器。可加 `-NoViewer` 或 `-BotCount 0`。客户端需另外打开，爆破服由账号服在开局时启动。
- [stop-local-server.bat](GTools/stop-local-server.bat) 停止这套脚本登记的服务。单独启动的账号服可在原控制台输入 `stop`。
- 「打开服务器实时日志」可按玩家和事件筛选。服务器日志在 `Logs/Server/`，启动面板日志在 `Logs/Launcher/`，Unity 构建日志在 `Logs/battle-build-*.log`。

### 配置工作台

在「游戏与服务」点击「打开网页配置」，面板会启动或复用本机 `http://127.0.0.1:8094` 服务。主页面编辑武器表和玩法表，「AI 助手知识」页维护游戏资料与爆破规则。

保存时，工作台会校验 [GConfig](GConfig) 中的源配置，并同步到 [Assets/Resources/Config](Assets/Resources/Config)。编辑器导入后重新进入玩法。已打包版本需要重建受影响的客户端或战斗服。关闭浏览器不会关停服务，可在面板点击「停止配置服务」。

### 按需检查

| 检查内容 | 在根目录执行 |
| --- | --- |
| 共享规则、配置与武器状态 | `dotnet run --project Tests/Core/CoreValidation.csproj` |
| 地图迁移、匹配与端口 | `dotnet run --project Tests/Tools/MapSelection/MapSelection.Tests.csproj` |
| 聊天路由与文字限制 | `dotnet run --project Tests/Tools/Chat/ChatRules.Tests.csproj` |
| Unity 程序集、场景和资源引用 | `powershell -NoProfile -ExecutionPolicy Bypass -File .\GTools\verify-architecture.ps1` |

日常开发按[协作约定](AGENTS.md)选择检查。常规构建不自动运行 Play Mode、客户端玩法回归、界面截图或性能跑测。

## Git 协作与提交范围

| 内容 | 提交方式 |
| --- | --- |
| Unity 工程 | 一起提交 `Assets/`、所有对应的 `.meta`、`Packages/` 和 `ProjectSettings/`。保留包锁文件及内嵌网络库 |
| 项目源码 | 提交 `GServer/`、`GTools/`、`GConfig/`、`Tests/`、手写项目文件、启动批处理和文档 |
| 二进制资源 | 按 [.gitattributes](.gitattributes) 使用 Git LFS。移动资源时连同原 `.meta` 移动 |
| 本地文件 | 按 [.gitignore](.gitignore) 排除 `ArtSource/`、`LocalAssistant/`、`data/`、`Library/`、`Builds/`、`.build-check/`、日志及个人设置 |

提交前用 `git status --short`、`git diff --cached --stat` 和 `git lfs status` 核对清单。账号文件与服务密钥只保存在本机。助手源码在 `GTools/LocalAssistant/`，与根目录存放模型的 `LocalAssistant/` 分开管理。

## 常见问题

| 现象 | 排查方法 |
| --- | --- |
| 能看到登录页，但注册或登录失败 | 确认本机 TCP `7777` 有账号服。「启动游戏」只打开客户端 |
| 切换启动方式后找不到账号 | 面板使用根目录 `data/accounts.json`。单独运行 `GTools/run-server.bat` 默认读取程序输出目录下的 `data/`。使用上方指定账号路径的命令可与面板共用数据 |
| 联机测试场能进，爆破无法开局 | 检查 `Builds/DemolitionServer/Blacktide.DemolitionServer.exe` 是否已构建。查看 `data/demolition/` 下对应对局的日志 |
| 提示端口已占用 | 检查 TCP `7777` 和 UDP `7778`、`7779`。面板只停止自己登记的进程，先从原启动入口停止旧服务 |
| 首次导入后缺模型或贴图 | 关闭 Unity，确认 Git LFS 已安装，运行 `git lfs pull` 和 `git lfs fsck`，修复下载错误后再打开工程 |

## 文档导航

| 主题 | 文档 |
| --- | --- |
| 玩法与地图 | [操作与当前实现范围](spec/gameplay-guide.md) · [琥珀集市路线与制作](GTools/Maps/AmberSouk/README.md) · [爆破模式](spec/demolition-mode.md) |
| 大厅与角色 | [登录、选角、配装和设置](spec/game-ui-guide.md) · [角色制作](GTools/Agents/README.md) · [历史截图与来源](ReadMeRes/screenshots/README.md) |
| 聊天与 niko | [聊天频道](spec/ai-assistant.md#大厅文字聊天) · [资料与当前状态](spec/ai-assistant.md#游戏资料与当前状态) · [知识工作台](spec/ai-assistant.md#网页知识工作台) · [组件打包](GTools/LocalAssistant/README.md) |
| 工程实现 | [开发指南](spec/development-guide.md) · [UI 规范](Assets/Scripts/GClient/Runtime/UI/ui-spec.md) · [网络模块](Assets/Scripts/GClient/Runtime/Network/network-spec.md) · [服务端迁移规划](spec/server-authority-plan.md) |
