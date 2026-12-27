# Reef 五人组

Blender 5.3.1 制作。文件输出在 `ArtSource/Reef/Operators`，按仓库约定留在本地。目录内的模型和渲染可以直接查看。重建还需要本地原始资产 `ArtSource/CS2Imports/CT_SAS/ctm_sas_animated.blend` 及项目中的动作和武器 FBX。

## 查看与编辑

- `Reef.blend` 为五人同场的编辑工程，`A1.blend` 等为五个独立工程。每个人的脸、发型、躯干、服装和鞋履在集合内分开。骨架默认隐藏，可在大纲视图中开启 LobbyRig 的可见性。修改前建议另存副本，重建会写回同名文件。
- `Portraits.png` 为统一正面近景，`Faces.png` 为转头近景，`Lineup.png` 与 `Back.png` 为全身。机械隼和花瓣无人机为独立展示件，不随人物 FBX 导出。面部表情固定，发束随头骨转动，衣摆由骨骼权重驱动。
- `A1.fbx` 等文件包含 LoadoutModel、LobbyRig、94 根骨骼和单个蒙皮网格。每人一张同名 `_Palette.png` 色板贴图，放在 FBX 旁。UV 采样色块，原始 Blender 工程保留分件和分材质。手部沿用项目手套网格与指骨权重，重新分色。
- `Motion.blend` 是将五份 FBX 重新导入后制作的独立动作预览。30 fps，16 段动作首尾直接相接，时间轴有标记。使用项目武器的手部挂点，手雷在投掷动作的 25% 时脱手隐藏。仅预览人物持握，未添加飞行轨迹、弹匣独立动画和枪口特效。

| 编号 | 角色 | 面部与轮廓 |
| --- | --- | --- |
| A1 | 破浪 | 宽下颌、挑眉、偏侧笑，蓝色单袖 |
| A2 | 折光 | 银发、斜切面甲、薄荷色飘带 |
| A4 | 赤隼 | 棱角下颌、上挑眉、红黑马尾与琥珀镜片 |
| A6 | 夜弦 | 高颧骨、窄长眼、紫色唇妆与分叉衣摆 |
| A8 | 青瓷 | 短下颌、杏眼、酒窝、双发髻与青花袖 |

## Unity 角色位

保留 `Assets/Resources/Loadout/EquipmentCatalog.asset` 的原 ID、阵营和资源引用。大厅和训练玩家读取本地选角。对战、爆破和训练靶仍按阵营读取默认位，CT 为破浪，T 为赤隼。大厅初始展示预制体保留原根节点，子物体引用破浪及其右手上的 M4A1-S。

| 角色 | CT 资源 ID | T 资源 ID | 原配色 |
| --- | --- | --- | --- |
| A1 破浪 | ctm_sas | tm_balkan_variantf | CT |
| A2 折光 | ctm_fbi | tm_leet_varianta | CT |
| A4 赤隼 | ctm_st6_variante | tm_phoenix | T |
| A6 夜弦 | ctm_swat_variante | tm_professional_varf | T |
| A8 青瓷 | ctm_gendarmerie_varianta | tm_jungle_raider_varianta | CT |

每个 ID 继续使用 `Assets/Art/Loadout` 下独立的 Characters、Prefabs 和 Thumbnails 文件。两队同一人的 FBX 内容一致，导入器分别映射到各自的 URP 材质。Textures 下的 `A1_CT.png` 等为 sRGB 色板，使用点采样，关闭压缩和 Mip Map。模型保留法线，材质没有法线贴图，导入时省略切线。原配色使用 `A1_Palette.png` 等，另一队使用 `Teams/A1_Alt.png` 等。头像取自 `Teams/A1_CT.png` 等，按上表 ID 写入 Thumbnails。保留工程中对应的 .meta。

## 动作时间轴

| 帧 | 动作 |
| --- | --- |
| 1–2 | 持枪待机 |
| 3–33 | 持枪前走 |
| 34–56 / 57–79 | 前跑 / 横跑 |
| 80–92 | 跳跃 |
| 93–94 / 95–119 | 持枪蹲姿 / 蹲走 |
| 120–132 / 133–225 | M4A1-S 开火 / 换弹 |
| 226–255 / 256–290 | 投掷准备 / 上手投掷 |
| 291–292 / 293–323 / 324–359 | 持刀 / 挥刀 / 刺刀 |
| 360–390 / 391–451 | 蹲下拆弹 / 蹲姿拆弹循环 |

常规蹲姿和蹲走取自原始 Blender 动作库，蹲下拆弹及其循环取自 Unity 项目拆弹 FBX。其余片段按 Unity 模型导入器 .meta 的帧区间读取。预览将每一帧的骨架空间矩阵换算到角色的绑定姿势。项目沿用原有动作和动画控制器。

## 本地重建和离线检查

从工程根目录在 PowerShell 执行。前三项会覆盖本地生成文件，不自动改写 Unity 资产。最后两项使用本地保留的旧角色 `ArtSource/Reef/Reference/ctm_sas.fbx` 作为骨架基准。省略 `--installed` 可以改为检查 Operators 下的导出文件。

```powershell
$blender = 'D:/SteamLibrary/steamapps/common/Blender/blender.exe'
& $blender -b --factory-startup --python-exit-code 1 -P GTools/Agents/build.py
& $blender -b --factory-startup --python-exit-code 1 -P GTools/Agents/team_art.py
& $blender -b --factory-startup --python-exit-code 1 -P GTools/Agents/preview_motion.py
& $blender -b --factory-startup --python-exit-code 1 -P GTools/Agents/check_motion.py -- --full --installed
& $blender -b --factory-startup --python-exit-code 1 -P GTools/Agents/check_files.py
```

`Geometry.json` 记录导出三角形和顶点数，`Checks.json` 记录骨架与变形检查摘要，详细报告位于 `.build-check/agents/motion.json`。最大单边伸长描述某一帧网格边长相对绑定姿势的最大增量，不能据此排除穿插。检查没有运行 Unity Play Mode，不涵盖游戏内的动画混合、IK、物理或帧率。
