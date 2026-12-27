# 琥珀集市 · Amber Souk

「琥珀集市」为默认地图，标识为 `amber-souk-v1`，本地竞技服默认使用 UDP 7778。旧选图记录中的沙二和小镇会自动迁移到琥珀集市，同时保留其他已选地图。地图是 144 × 128 米的 3D 场景。相机沿用项目的俯视和遮挡淡化，角色可走区域同高，不能进入屋顶或装饰门。

## 动线

- 灰色主路从南到北分为 A 码头长街、中路井庭、B 布市折巷。T 和 CT 出生地各有一条街横向连通三路。中间只留两条浅黄色小道，沿船厂北墙向西去 A，沿染坊北墙向东去 B。
- A 货场位于 `(-52, 0, 10)`，起重机和装卸仓库附近适合远距离交火。B 内院位于 `(52, 0, 9)`，布摊迫使进攻方转角入场。两处下包半径均为 3.5 米。
- 圆塔城堡、在建木船、调色染缸和水庭为封闭街区。浅河只在街面露出，三处桥面与河滩均可通行，没有桥下路线。过河不改变移动速度。
- 53 片黄绿色草丛可穿行。敌人处于草中时，只有进入同一片草才恢复正常的视线判断。角色与装备、敌方雷达、瞄准提示和机器人感知采用相同的草丛边界。队友可见，草不拦子弹。开火不自动显形，枪声、弹道和此前的目击信息仍可能暴露位置。网络快照仍同步角色坐标。深色高绿篱带实心石座，属于实体掩体。
- 爆破模式双方各有 5 个出生位，南侧进攻方以 (8, −47) 为中心，北侧防守方以 (1.6, 62) 为中心。竞技模式双方各有 4 人，在 Z = ±47 米交错分配。训练起点为 (8, −47)。

## 静态几何基准

按 0.4 米导航半径将实体矩形向外扩展，再连接可见的障碍角点求最短路。表内是各阵营最快出生位到下包圈边缘的估算。按每秒 7 米连续冲刺计算，未计入武器、交火、转向和队友阻挡。

| 路程 | A 点 | B 点 |
| --- | ---: | ---: |
| 进攻方 | 86.96 米，12.42 秒 | 87.38 米，12.48 秒 |
| 防守方 | 73.80 米，10.54 秒 | 73.88 米，10.55 秒 |
| 防守方先到 | 1.88 秒 | 1.93 秒 |

A、B 中心之间最短路约 111.37 米，冲刺约 15.91 秒。从每个圆心沿 720 个水平方向计算首个实体遮挡，A 点平均无遮挡距离为 16.60 米，B 点为 7.75 米。视野角、观察距离、草丛隐身和道具会进一步限制观察。实际平衡性需要对局数据评估。

## 制作和重建

地图使用 `Assets/Art/Maps/AmberSouk` 内的 FBX、材质、布局数据和预制体。打开 Unity 工程无需运行 Blender。

1. `layout.py` 定义建筑占地、出生、包点、9 条机器人开局路线和 10 个守位。`streets.py` 定义街巷、河流、草丛边界和路面烘焙。`greenery.py`、`river.py` 创建草叶、木桥和浅滩。`fort.py`、`wharf.py`、`riad.py`、`oasis.py` 生成四个地标。`east.py`、`west.py` 和 `build.py` 负责沿街建筑、材质、标记和导出。Unity 的 X、Z 对应 Blender 的 X、Y，高度使用 Blender Z。
2. 在项目根目录运行下列命令。脚本从空场景重新生成模型、两张贴图、布局和渲染，运行前将手改的源文件另存。Blender 使用自带的 NumPy。第二条命令只需要 Python 3.9 以上版本的标准库。

```powershell
& 'D:\SteamLibrary\steamapps\common\Blender\blender.exe' --background --factory-startup --python-exit-code 1 --python GTools/Maps/AmberSouk/build.py
python GTools/Maps/AmberSouk/check_layout.py --details
```

3. 在 Unity 编辑器选择 `OperationBlacktide/Maps/Generate Amber Souk gameplay scenes`，或使用批处理入口 `OperationBlacktide.EditorTools.BuildAmberSouk.Build`。生成训练 HUD 武器图标需要图形设备。等待日志出现 `AMBER_SOUK_CONTENT_PASS`。此入口会调用训练和大厅界面生成器，无需进入 Play Mode。
4. 同步新地图目录与所有 .meta、三个场景、雷达资源、选图缩略图、LobbyPanel.prefab 和 EditorBuildSettings.asset。构建客户端、战斗服与爆破服时使用同一版预制体。服务器端会去掉渲染网格，保留碰撞和草丛判定。

本地 `ArtSource/AmberSouk/AmberSouk.blend` 含内嵌贴图与多个相机。`Overview.png` 是隐藏外围远景后的总览，`Plan.png` 为正俯视图，`Market.png`、`Vista.png`、`LongA.png`、`Street.png`、`AmberSouk.png` 均来自 Blender 渲染。该目录按项目惯例仅保存在本机，可通过脚本重建。
