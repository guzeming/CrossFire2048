# AI 助手模块：niko

[返回项目首页](../README.md) · [游戏内界面](game-ui-guide.md#显示设置与离线助手) · [安装与打包说明](../GTools/LocalAssistant/README.md)

niko 是大厅里的可选中文语音与文字助手。玩家通过麦克风说话，助手在本机完成语音识别、生成回复和语音播放，同时显示双方字幕。它可以闲聊、查询现有游戏资料，以及回答大厅当前页面、角色、装备和已同步的队伍/房间状态；目前不替玩家点击界面、控制角色，也不读取实时对局。

![大厅 AI 助手的字幕、声纹与打断入口](../ReadMeRes/screenshots/assistant.png)

*历史 UI 布局验证图：真实助手界面叠加已有大厅截图背景，不是完整大厅端到端截图。图中玩家声纹为青色，助手声纹为金色。来源见 [截图记录](../ReadMeRes/screenshots/README.md)。*

[对话操作](#对话操作) · [文字聊天](#大厅文字聊天) · [安装与启用](#安装与启用) · [处理架构](#处理架构) · [组件发布](#可选组件发布) · [代码与资源](#代码与资源) · [知识工作台](#网页知识工作台) · [当前限制](#当前限制)

## 对话操作

| 操作或状态 | 行为 |
| --- | --- |
| 大厅按 **T**，或点击助手入口 | 开始一轮录音；模型尚未就绪时先等待加载 |
| 录音时再次按 **T** | 提交当前语音，进入识别与回复流程 |
| 说完后停顿 | 识别器结合端点判断结束，静音阈值约 0.8 秒；每轮最长约 30 秒 |
| 助手思考或说话时按 **T** | 取消旧回复，开始新一轮录音 |
| 没有有效语音 | 提示没听清，不把静音当成一次有效对话 |
| 打开弹窗或切换场景 | 取消当前助手回复或录音 |
| 在输入框打字或窗口失焦 | 停止语音交互；已经提交的文字回复继续生成 |
| 关闭助手并保存，或退出大厅 | 停止录音与播放，释放助手及模型进程 |

玩家字幕随识别结果更新，助手字幕随生成结果更新；界面保留当前一轮内容，过长文字显示末尾。声纹由实际输入或播放音频的分段 RMS 驱动，思考阶段显示状态文字。

最近四轮完整对话只保存在助手进程内存中，释放进程后清除。模块不将玩家录音、字幕或聊天记录写入磁盘；对话不走云端 API。下载组件需要联网，与本地对话是两个独立流程。

## 大厅文字聊天

大厅左下角的聊天条默认收起。点击或按 Enter 展开；输入文字后按 Enter / 点击发送，Esc 收起。输入中文时，确认候选词不会直接发送。输入框获得焦点时，字母 T 不会启动录音。

| 频道 | 对话范围 |
| --- | --- |
| 世界 | 当前账号服务器的在线玩家；跨场景接收，回大厅可查看 |
| 组队 | 爆破大厅真实队伍成员，由服务器确定成员名单；房间分队不是组队频道 |
| 私聊 | 填写对方完整登录账号名，仅指定在线玩家和发送者可见；不支持离线留言 |
| AI · niko | 本机离线助手，流式文字回复，默认不合成或播放音频；复用当前游戏资料与状态 |

网络频道每条最多 300 字符，服务器限制发送频率并返回发送结果。发送中、离线对象、无队伍、发送失败和回执超时都有提示；超时不会自动重发。客户端每个频道最多保留 100 条内存记录，退出登录或断线时清除。聊天文字禁用富文本，不允许以换行伪装其他发言。世界/组队/私聊内容不会转发给 niko，AI 内容不会发给账号服务器。

AI 频道的设置按钮打开已有设置页，组件默认仍为关闭。助手忙时可停止回复，或发送新问题打断；语音最终识别和回复也会同步到 AI 聊天记录。首次加载期间输入保留，等待就绪后发送。

需同时更新客户端和账号服务器，然后重启账号服务器、重新进入大厅。原有服务器绑定和联网部署方式保持现状；本次新增聊天消息协议不代表公网部署已完成。1.2.0 组件通过 `textChatVersion` 协商文字聊天能力，旧组件会提示更新，开发机复用已有模型。

检查入口：`dotnet run --project Tests/Tools/Chat/ChatRules.Tests.csproj` 为纯内存收件人路由与文本约束检查，不启动服务器、TCP 测试客户端或 Unity；`Tests/Tools/Chat/verify_niko_text.py` 可选地运行本地组件，检查新名字、模型文字回复和零音频输出，不使用麦克风。遵循项目约定，日常构建不自动运行多人客户端或界面回归。

## 安装与启用

开发环境需要 Windows x64 和构建工具所需的 .NET 8 SDK。文字聊天不需要麦克风或中文桌面语音；语音交互另需这两项。在仓库根目录执行：

```powershell
# 首次准备本机运行程序、识别模型和对话模型。
powershell -ExecutionPolicy Bypass -File GTools/LocalAssistant/setup.ps1
```

首次安装会下载并校验模型和推理引擎，输出到本机 `LocalAssistant/`；已准备模型后，可用 `setup.ps1 -SkipModels` 只更新运行程序。Unity 工程导入、训练和联机不要求安装助手。

安装好本地组件后，到「设置 → AI 助手」开启并保存。返回大厅后按 **T** 说话，或按 **Enter** 打开「AI · niko」频道输入文字。助手默认关闭，关闭开关会保留已安装的模型。

> 仓库已包含组件安装器、[打包脚本](../GTools/LocalAssistant/package.ps1)和 [1.2.0 组件清单](../Assets/Resources/Config/AssistantPackage.json)。[下载源配置](../Assets/Resources/Config/OptionalContentSource.json)的 `baseUrl` 仍为空，未安装组件时设置页会显示「尚未发布」。开发机可使用上面的 `setup.ps1`，游戏内下载需要先发布组件并配置地址。

## 游戏资料与当前状态

游戏代码通过本地管道提供资料和状态，不依赖模型记忆训练数据。`AssistantGameContext` 每轮从当前大厅面板与配装存档采集页面、模式、CT/T 配装阵营、角色、主武器、展示武器和预览武器；录音中每 0.5 秒检查变化，手动提交前再次刷新。配装槽位不是对局背包，预览不表示装备，房间分队也不等于大厅配装阵营。

队伍、队长、匹配阶段、房间人数、分队和准备状态读取已有 `DemolitionGateway` 服务端响应。没有收到响应、离线或超过 5 秒未更新时明确标为未知；不会为了回答问题创建连接、组队或改设置。账号令牌、房间密码、邀请号与对局票据不传给助手。

玩法、按键和菜单资料维护在 `GConfig/AssistantGuide.json`，通过网页知识工作台保存并导出到 `Resources/Config/AssistantGuide.json`。初始内容来自现有说明与 `LobbyPanel` 实现；`GTools/LocalAssistant/export-guide.py` 现在只生成待审阅的 `.build-check/assistant-guide-from-docs.json`，不覆盖手工编辑。武器和规则数值在运行时读取 `Weapons.json` 武器表、`Modes.json` 玩法表及 `DemolitionRules.json`；联机测试步枪是武器表中的 `battle_m4` 记录，爆破武器参数复用服务端的 `DemolitionEconomyComponent.CreateWeaponInfo`。例如训练 AK-47 基础伤害为 36，而爆破 AK-47 为 30，必须区分模式。

当前小模型在验证中出现过混淆数值和沿用旧状态，因此具体状态、数值、按键和已知入口采用游戏数据直接组织答案，再走同一字幕和语音合成链路。闲聊仍调用 Qwen，并带入本轮状态和按问题筛选的资料。未知参数明确说没有资料；当前不保证能理解所有复杂问法，不查询敌人位置、实时血量或战绩。

使用 `Tests/Tools/AssistantContext/ExportAssistantContextChecks.cs` 在隔离 Unity 编辑器中导出真实预制体/配置的合成状态快照，再运行 `Tests/Tools/AssistantContext/verify_model.py` 验证离线助手实际文本和语音输出；问答报告区分 `game_data` 与 `model`。这是资料与状态专项验证，不代表完整麦克风或联网游戏回归。

## 处理架构

```mermaid
sequenceDiagram
    participant P as 玩家
    participant U as Unity 大厅 UI
    participant H as 本地助手进程
    participant L as llama.cpp / Qwen
    participant T as Windows 中文语音
    P->>U: 按 T 并说话
    U->>H: 标准输入管道：游戏资料、当前状态、分块 PCM 与轮次 ID
    H->>H: sherpa-onnx 流式中文识别
    H-->>U: partial / final：更新玩家字幕
    H->>H: 游戏数据查询先生成准确答案
    H->>L: 闲聊经本机 HTTP：本轮状态、相关资料与最近对话
    L-->>H: 流式生成回复
    H-->>U: reply：更新助手字幕
    H->>T: 按句合成语音
    T-->>H: PCM 音频
    H-->>U: audio：标准输出管道传回音频
    U-->>P: 排队播放语音、显示字幕与声纹
```

Unity 采集 16 kHz 麦克风音频，通过子进程标准输入/输出交换 JSON 消息；音频以 Base64 PCM 传输。`turn` 标识当前轮次，打断后递增，迟到的旧回复不会覆盖新一轮字幕。

识别使用 **sherpa-onnx + 中文流式 Zipformer small CTC INT8**；对话使用 **llama.cpp + Qwen2.5-1.5B-Instruct Q4_K_M**；语音合成使用本机已安装的 Windows 中文语音。当前默认对话后端使用 Vulkan。模型服务只监听 `127.0.0.1`，每次启动使用随机本机令牌。

助手的加载、监听、思考、说话和错误状态由 `LobbyVoiceAssistant` 管理。关闭设置页与退出大厅有不同作用：前者可以保留后台下载，后者会释放语音对话进程；正在下载的组件由跨场景安装对象单独管理。

## 可选组件发布

```mermaid
flowchart LR
    subgraph Release["开发与发布"]
        direction TB
        Prepare["准备运行程序与模型"] --> Pack["package.ps1：生成 ZIP、清单与哈希"]
        Pack --> Publish["上传到项目 HTTPS 地址"]
        Publish --> Config["配置下载源并构建客户端"]
    end
    subgraph Player["玩家安装与使用"]
        direction TB
        Download["主动下载 / 暂停 / 续传"] --> Verify["校验 ZIP 与每个文件"]
        Verify --> Install["独立版本目录安装"]
        Install --> Enable["开启助手并保存"]
        Enable --> Chat["大厅离线语音对话"]
    end
    Release --> Player
```

打包脚本将运行程序、llama.cpp、语音识别模型和对话模型封装为一个可选组件。基础游戏携带清单、下载源配置和安装器。模型与本地运行程序单独分发。

```powershell
# 先准备 LocalAssistant/，再生成一个新的发布版本。
powershell -ExecutionPolicy Bypass -File GTools/LocalAssistant/package.ps1 -Version 1.2.0
```

输出位于 `Builds/OptionalContent/ai-voice/<版本>/`，包含 ZIP、`manifest.json` 和发布说明。1.2.0 版增加 niko 文字聊天协议，保留游戏资料与状态协议，约 **1.20 GB 下载量、1.34 GB 安装空间**；首次安装还需临时容纳 ZIP 与解压文件，合计约 **2.54 GB**。具体数值以发布清单为准；下载地址仍未配置，组件尚未在线发布。

下载源使用 `Assets/Resources/Config/OptionalContentSource.json` 的 `baseUrl`；当前留空，不会回退到模型原厂地址。开发用 `setup.ps1` 则从固定上游地址准备依赖。玩家的安装流程校验 ZIP 和逐文件 SHA-256，支持后台限速、暂停、断点续传与重试，成功安装后清理 ZIP 缓存；下载失败不将暂存目录当作可用组件。

| 内容 | 保存与协作规则 |
| --- | --- |
| `GTools/LocalAssistant/` | 助手源码、开发安装脚本和打包实现，随源码提交 |
| `Assets/Resources/Config/AssistantPackage.json`、`OptionalContentSource.json` | 组件清单与下载源配置，随客户端源码提交和构建 |
| 项目根目录 `LocalAssistant/` | 开发机运行时与模型，保留在本机，不提交 Git |
| `Builds/OptionalContent/` | 待发布组件包，不提交 Git |
| `Application.persistentDataPath/LocalAssistant/` | 玩家下载缓存与版本化安装目录，不提交 Git |

正式发布需上传完整组件，并配置下载地址、保留第三方声明和许可证。当前没有远端清单热更新；修改清单或下载地址后需要重新构建客户端。详细操作随实现维护在 [安装与打包说明](../GTools/LocalAssistant/README.md)。

## 代码与资源

| 入口 | 职责 |
| --- | --- |
| [LobbyVoiceAssistant.cs](../Assets/Scripts/GClient/Runtime/Features/Lobby/LobbyVoiceAssistant.cs) | 大厅挂载、麦克风、状态切换、字幕、音频播放、输入阻断与清理 |
| [LobbyVoiceWaveform.cs](../Assets/Scripts/GClient/Runtime/Features/Lobby/LobbyVoiceWaveform.cs) | 根据实际音频绘制声纹 |
| [LocalAssistantProcess.cs](../Assets/Scripts/GClient/Runtime/Features/Lobby/LocalAssistantProcess.cs) | 本地子进程、消息管道与异步退出 |
| [LocalAssistantSettings.cs](../Assets/Scripts/GClient/Runtime/Features/Lobby/LocalAssistantSettings.cs) | 默认关闭的本机开关、保存与变更事件 |
| [LocalAssistantInstallation.cs](../Assets/Scripts/GClient/Runtime/Features/Lobby/LocalAssistantInstallation.cs) | 查找本地依赖并管理跨场景的组件安装 |
| [Program.cs](../GTools/LocalAssistant/Program.cs) | 识别、对话模型启动、上下文、流式回复、合成与取消 |
| [LobbyAssistant.prefab](../Assets/Resources/UI/LobbyAssistant.prefab) | 助手面板、字幕、按钮与声纹的布局资源 |

界面资源可以直接在 Unity 中编辑。重建入口为 `OperationBlacktide/Lobby/Build Offline Voice Assistant`，大厅由 `LobbyPanel` 挂载助手。[组件下载代码](../Assets/Scripts/GClient/Runtime/Content/Packages)只负责可选组件的分发。

## 网页知识工作台

启动现有网页配置工具后，打开 `http://127.0.0.1:8094/assistant.html`，或点击配置工作台顶部的「AI 助手知识」。只监听本机回环地址，无云端依赖。

- **文字知识**：编辑标题、检索关键词、来源和正文；可新增、删除自定义条目。12 个内置 ID 固定，最多 64 条、每条正文 2500 字符，总内容最多 32000 字符。
- **游戏数值**：显示从武器表、玩法表、爆破规则和真实角色目录生成的资料。武器与玩法跳转到对应数据表；爆破计时与经济参数可在当前页面编辑。爆破武器仍来自 `DemolitionEconomyComponent.CreateWeaponInfo`，标为只读，防止产生和实际玩法不一致的副本。
- **状态来源**：列出页面、角色、配装、队伍和房间的代码读取位置；表单只修改网页试问的示例，不连接运行中的游戏、不改存档。
- **试问助手**：使用当前草稿与示例状态，复用离线助手的 `GameFactAnswers` 和 `GameContextPrompt`。显示直接回答、检索候选、传给模型的提示词。网页不会启动模型或语音，需生成的对话明确标为提示词预览。
- **保存与导出**：将知识与爆破规则写回 `GConfig/` 并同步 `Assets/Resources/Config/`；保护并发编辑，发现版本冲突会拒绝覆盖。下载知识 JSON 可保留当前草稿。Unity 完成资源导入后，新一轮对话读取资料；已有发行包需重新构建客户端。知识存放在客户端资源中，编辑知识无需重新下载或训练模型。

`Import Portable Config` 也校验并导出知识文件。Unity 与网页复用 `AssistantKnowledgeFacts` 生成数值说明。`node GTools/GameConfigEditor/verify-assistant.cjs` 在临时目录测试编辑、保存、重新读取、导出、资料回答、状态变更及错误保护，不修改正式游戏数值，不运行 Play Mode。

## 当前限制

- 当前面向 Windows x64，文字对话需要可运行本地模型的设备；语音另需本机中文语音和麦克风。缺少语音依赖仍可文字聊天。
- 首次模型加载和回复速度取决于设备、模型预热、识别断句及语音合成，不承诺固定响应延迟。
- 中文识别可能出现同音字错误，系统语音自然度有限；聊天回答不能代替游戏内的权威状态或规则数据。
- 没有操作游戏的工具调用，也没有实时读取对局、控制队友或替玩家战斗的能力。战斗 AI 属于另一套服务器模块。
- 下载组件需要联网，安装完整后对话可离线进行；下载过程中不能提前使用尚未安装完成的助手。
