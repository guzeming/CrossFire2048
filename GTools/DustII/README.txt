沙二 Unity 导入流程（历史记录）

DustII 的资源和场景已归档。当前大厅仅提供琥珀集市和测试靶场，旧版 DustII 选项会转到琥珀集市。以下路径和操作说明对应归档版本。

项目资源：Assets/Art/Maps/DustII
独立场景：Assets/Scenes/DustII.unity
地图预制体：Assets/Art/Maps/DustII/Prefabs/DustII.prefab

旧版可在大厅模式菜单点击“训练场”进入 DustII。
场景会生成大厅所选阵营的角色和主步枪，使用俯视跟随相机。
WASD 移动，Shift 疾跑，空格跳跃，鼠标控制朝向，滚轮缩放。
角色使用 CharacterController，支持地面/墙体碰撞、重力和跌落后重生。
TrainingCharacterAnimator 使用实际碰撞后的速度驱动八方向步行/跑步和跳跃动画。
动作方向相对于角色朝向计算，支持倒退和横移；停止、顶墙或打开弹窗时回到待机。
待机使用 idle_rifle 战斗瞄准姿势；移动和跳跃保留完整躯干/手臂补偿，
让枪口保持朝向人物正前方。角色位移由控制器统一负责。
按 Esc 或点击“返回大厅”打开确认框；继续训练或再次按 Esc 关闭弹窗，
确认后保留登录会话返回大厅。弹窗打开时禁用移动、转向和缩放输入。
编辑器直接运行 DustII 也会生成默认角色；此时无登录会话，退出时进入登录页。

资源保留原始地图尺寸（米）、3599 个源 Mesh、UV、法线和原分辨率 PNG。
地图分为 9 个 FBX 文件；14 个原引擎遮光辅助网格未导入可见地图。
地图预制体禁用其中 45 个烟尘、蒸汽和光束特效面片，实际显示 3554 个 Mesh。
这些面片使用 materials/effects/smoke/ 下的 Source 2 专用特效材质；普通 URP/Lit
无法还原其遮罩、深度羽化和透明效果，会变成棕色实体薄片。禁用对象同时移除其
碰撞、阴影和射线遮挡；地面、建筑、车辆、门窗及其碰撞保持不变。
材质转换为 URP/Lit，ORM 转换为 Unity 金属度/光滑度/AO 通道。
Source 2 的层混合、专用着色器、植被动画和原始烘焙光照没有转换。
实体网格附加非凸 MeshCollider，保持模型表面的形状。dust_crates 下带 decals
后缀的材质包含完整箱面，仍按实体处理；门栅、铁丝网和金属挡板也提供碰撞。
普通贴花、透明效果和植被不参与碰撞。此导入步骤不还原原游戏的玩家裁剪体、
触发器、导航或玩法逻辑；项目的战斗场景另行烘焙导航。

Source 2 glTF 的纹理适配会丢失部分颜色贴图的透明通道，导致草叶、围栏和
贴花露出整张面片。40 张 MASK/BLEND 颜色图已从原始 VTEX 恢复 Alpha，
保留现有 RGB、尺寸、UV 和 .meta。重新导出原始地图后，先运行：
python GTools/DustII/restore_alpha.py --archive <CS2/game/csgo/pak01_dir.vpk> --exporter <Source2Viewer-CLI.exe>
仅需更新现有 Unity 贴图时可加 --publish；解码日志和逐图 Alpha 范围保存在
.build-check/dustii-alpha。prepare_import.py 会拒绝缺少透明通道的裁切/透明贴图。

Assets/Scripts/Editor/Build/DustIIGeometry.cs 统一维护碰撞分类及三处油桶、气瓶、陶盆
的落地修正，BuildDustII 自动应用。修正使用相对原始 FBX 的绝对偏移，重复
执行不会累积下沉。吊装托盘、阳台摆件、正常箱体堆叠和混合多个道具的网格不自动吸地。
编辑现有地图可执行 OperationBlacktide/Maps/Repair Dust II Geometry，随后执行
Operation Blacktide/Battle/Generate arena scenes，同步客户端/服务端碰撞、导航和雷达。

生成脚本位于 GTools/DustII 和 ArtSource/CS2Imports/Scripts。
重建顺序：
1. 用 Blender 后台运行 ArtSource/CS2Imports/Scripts/export_dustii_unity.py。
2. 用带 Pillow 的 Python 运行 GTools/DustII/prepare_import.py。
3. Unity 2022.3.47f1c1 后台打开 .build-check/dustii-import，执行 BuildDustII.Run。
4. 查看 Validation/import_report.json、DustII_Unity_Overview.png 和 import.log。
5. 验证成功后运行 GTools/DustII/publish_import.ps1，将资源连同 .meta 复制到项目。
6. 重建地图后执行 Unity 菜单 OperationBlacktide/Training/Build Dust II Training，
   恢复训练场出生点、角色预制体、相机控制器和训练 UI。

BuildDustII 在生成预制体及碰撞前自动执行 DustIIEffectCleanup.Apply，避免重新导入
后又出现特效薄片。仅修复旧地图时，在暂存项目执行 DustIIEffectCleanup.Run，查看
Validation/effect_cleanup_report.json 和 effects_*_before/after.png，验证后仅复制
Prefabs/DustII.prefab（保留 .meta），不覆盖当前训练场场景或其他资源。

导入工作使用独立暂存项目。已有大厅、登录场景和 Build Settings 不由此流程修改。
日常修改按项目 AGENTS.md 做编译、资源和静态几何检查；不自动运行 Play Mode、
玩法或界面回归。旧的运行时验证入口已移除，不由地图导入流程恢复。

移动动画资源：Assets/Art/Training/RifleLocomotion.fbx（21 个运动片段及 1 个战斗待机姿势，复用本地已导出的 CS2 动作）。
动画控制器：Assets/Resources/Gameplay/Locomotion.controller。
重建动画：Blender 后台执行 ArtSource/CS2Imports/Scripts/export_training_locomotion.py，
传入 --output Assets/Art/Training，再执行 Unity 菜单
OperationBlacktide/Training/Build Character Animations。
