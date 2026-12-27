# 游戏内界面介绍

[返回项目首页](../README.md) · [玩法介绍](gameplay-guide.md) · [AI 助手模块](ai-assistant.md) · [UI 开发规范](../Assets/Scripts/GClient/Runtime/UI/ui-spec.md)

本文集中展示登录、大厅、选角、装备、显示设置与离线助手。训练 HUD、武器菜单和爆破部署界面随对应玩法说明，见 [训练场](gameplay-guide.md#训练场与战斗表现) 和 [爆破模式](gameplay-guide.md#爆破与联机玩法)。文中的文件路径和命令均以仓库根目录为基准。

[大厅概览](#大厅概览) · [账户与登录](#账户登录与场景流程) · [角色与装备](#大厅角色与装备) · [设置与离线助手](#显示设置与离线助手)

## 裂彩特勤

![黑潮行动小队主视觉](../Assets/Resources/UI/Prism/StrikeTeam.png)

*上图为登录与加载使用的原画。下方游戏截图记录旧版界面，可用于查找功能和对照流程。*

| 界面 | 操作 |
| --- | --- |
| 登录 | Tab、Shift+Tab 切换焦点。账号框回车进入密码框，密码框回车登录。 |
| 大厅 | Q / E 切换大厅、选角、装备与生涯。点击立绘进入选角，点击展示武器直达对应槽位。 |
| 选角 | 切换 CT 或 T 后，点击头像或按 1 至 5 选人。 |
| 模式与地图 | 勾选地图后点击“完成”或按 Esc 收起。点击“开始游戏”进入所选模式。 |
| 设置 | 支持撤销修改和 Ctrl+S 保存。开启性能统计后可按 F10 展开详细数据。 |
| 训练菜单 | 在武器页按 1 至 4 切换分类，装备后保留列表位置，Esc 返回上一级。 |

[角色立绘图集](../Assets/Resources/UI/Prism/Roster.png) · [大厅机库原画](../Assets/Art/Lobby/Hangar/Textures/PrismHangar.png)

## 大厅概览

![黑潮行动大厅：实时角色、模式入口与黑金界面](../ReadMeRes/screenshots/lobby.png)

*旧版大厅截图，使用验证账号。当前地图选项见下方的场景流程。*

本文图片来自实际项目的场景、界面与验证输出；测试数据、相机输出和布局预览在图下标注。采集日期、历史来源及原图哈希见 [截图来源](../ReadMeRes/screenshots/README.md)。截图展示对应版本的画面，不表示所有玩法已有同等功能覆盖。

## 账户、登录与场景流程

![登录页：账号、密码、登录和注册入口](../ReadMeRes/screenshots/login.png)

*旧版登录面板，截图前已清空表单。新版使用上方的「裂彩特勤」原画，账号和密码框位于左侧。*

`SampleScene` 已配置登录 UI。注册、登录及错误提示通过 `AuthClient` 和 TCP 服务完成；成功后由 `GameSceneFlow` 保留会话并切换到大厅。Windows 使用凭据管理器记住最后一次成功登录信息，按服务器区分，仍需点击登录；密码不写入项目文件或 PlayerPrefs。

```mermaid
flowchart LR
    Login["SampleScene / LoginPanel"] -->|登录成功| Lobby["LobbyScene / LobbyPanel"]
    Lobby -->|训练场| Training["所选训练场景，默认 AmberSouk"]
    Lobby -->|票据与战斗端点| Battle["联机或爆破，默认 AmberSoukBattleArena"]
    Training -->|返回| Lobby
    Battle -->|退出或对局结束| Lobby
    Lobby -->|退出登录或账号连接断开| Login
```

应用服务 `GameSceneFlow`、账号连接和 `UIRoot` 跨场景保留。未登录直接进入大厅会返回登录页。琥珀集市的训练、联机客户端和专用服务端场景依次为 `Assets/Scenes/AmberSouk.unity`、`Assets/Scenes/AmberSoukBattleArena.unity` 和 `Assets/Scenes/AmberSoukBattleServer.unity`。第三个场景仅供服务端使用。

在大厅右下角打开「选择模式与地图」，可勾选「琥珀集市」「测试-靶场」。至少保留一张。只勾选一张即可固定地图，多选时训练场由客户端随机选择，联机和爆破按服务端下发的地图加载。首次使用默认选中琥珀集市。旧版沙二和小镇选项会自动迁移到琥珀集市，保留已选的其他地图。

客户端默认服务器由 `Assets/Scripts/GClient/Runtime/App/AppConfig.cs` 及对应资源配置，开发默认 `127.0.0.1:7777`。账号服控制台支持 `help`、`status`、`accounts`、`clients`、`sessions` 等命令。场景对象组成、预制体登记和凭据验证见 [开发实现细节](development-guide.md)。

## 大厅、角色与装备

| 角色选择 | 双阵营装备配置 |
| --- | --- |
| <img src="../ReadMeRes/screenshots/agents.png" alt="大厅选角页面" width="440"> | <img src="../ReadMeRes/screenshots/loadout.png" alt="大厅装备页面" width="440"> |

*旧版选角和装备页使用测试会话。当前角色造型见[立绘图集](../Assets/Resources/UI/Prism/Roster.png)。*

CT / T 各有 5 名角色，支持实时模型、旋转和检视。装备页提供手枪、步枪、狙击、微冲、重型与装备分类，包含经典替换槽位及大厅展示武器选择。

角色与装备按账号保存到本机，两个阵营独立配置。大厅、训练与战斗共用 `EquipmentCatalog`；大厅选择不会绕过联机服务端的装备与购买校验。源目录为 `Assets/Art/Loadout/`，运行时目录为 `Assets/Resources/Loadout/`。

## 显示设置与离线助手

| 显示设置 | 大厅助手布局 |
| --- | --- |
| <img src="../ReadMeRes/screenshots/settings.png" alt="全屏、分辨率与性能统计设置" width="440"> | <img src="../ReadMeRes/screenshots/assistant.png" alt="大厅语音助手字幕与声纹布局预览" width="440"> |

*左图为显示设置验证输出；右图为真实助手 UI 叠加已有大厅截图的布局验证，不是完整大厅端到端截图。*

大厅右上角设置可切换全屏、分辨率和性能统计，保存后下次启动恢复；未保存退出时有处理提示。大厅 Esc 打开设置、返回登录或退出游戏的菜单。

在大厅按 **Enter** 或点击左下角聊天条，可切换世界、组队、私聊和 AI · niko 频道。按 **Esc** 收起。私聊需要填写在线玩家的完整账号名。详见[大厅文字聊天](ai-assistant.md#大厅文字聊天)。

**niko** 是可选的本地助手，默认关闭。安装后在设置里开启并保存，即可在 AI 频道打字，或按 **T** 录音。仓库中的下载地址为空，新环境会看到「尚未发布」。开发机可按[安装与启用](ai-assistant.md#安装与启用)准备组件，训练和联机无需模型。

