"""Export selected player-facing paragraphs from repository docs; numeric tuning stays in runtime config."""
import hashlib
import json
import pathlib
import argparse

ROOT = pathlib.Path(__file__).resolve().parents[2]
gameplay = "spec/gameplay-guide.md"
ui = "spec/game-ui-guide.md"

def paragraph(path, prefix):
    matches = [line.strip() for line in (ROOT / path).read_text(encoding="utf-8-sig").splitlines() if line.startswith(prefix)]
    if len(matches) != 1:
        raise ValueError(f"Expected one paragraph: {path}: {prefix}")
    return matches[0]

facts = []
def add(id, title, keywords, source, text):
    facts.append(dict(id=id, title=title, keywords=keywords, source=source, text=text.replace("**", "")))

controls = [line for line in (ROOT / gameplay).read_text(encoding="utf-8-sig").splitlines() if line.startswith("| ") and not "img " in line]
controls = [line for line in controls if any(line.startswith("| " + key) for key in ("WASD", "鼠标", "右键", "中键", "P |", "1 /", "Esc"))]
add("controls.training", "训练场按键", "按键 键盘 操作 移动 跑 跳 攻击 换弹 瞄准 视角 第一人称 俯视 P WASD Shift Space R Esc 切枪", gameplay,
    "训练场操作：" + "；".join(line.strip("| ").replace(" | ", "：") for line in controls))
for id, title, keywords, path, prefix in [
    ("grenades", "训练场投掷物", "手雷 闪光 烟雾 燃烧 投掷 取消 灭火", gameplay, "手雷、闪光弹"),
    ("demolition.entry", "爆破组队和房间", "爆破 组队 队伍 匹配 房间 邀请 AI 补齐 人机 等待 重连", gameplay, "大厅选择爆破模式"),
    ("demolition.rules", "爆破胜负与装备", "爆破 死亡 复活 购买 商店 枪 C4 拾取 安装 拆除", gameplay, "每回合一条命"),
    ("demolition.controls", "爆破操作", "爆破 按键 购买 B E Tab V 交互 战绩 观战", gameplay, "AI 由服务器控制"),
    ("battle.mode", "联机测试场", "联机测试场 模式 人数 人机 复活", gameplay, "“联机测试场”是"),
    ("loadout", "大厅角色和装备", "装备 角色 阵营 CT T 保存 账号 生效", ui, "角色与装备按账号保存"),
    ("settings", "大厅设置入口", "设置 分辨率 全屏 性能 帧率 保存 退出 登录 Esc", ui, "大厅右上角设置"),
]:
    add(id, title, keywords, path, paragraph(path, prefix))
add("menu", "大厅导航", "大厅 菜单 选角 装备 生涯 训练 进入 模式", "LobbyPanel.cs / LobbyLoadoutView.cs",
    "大厅顶部有大厅、选角、装备、生涯。选角页可切换CT/T并选择角色；装备页可预览武器，点击装备才保存，预览不等于已装备。大厅通过模式选择器选训练场即进入训练；选爆破模式后点击进入游戏打开部署面板；联机测试场也是独立入口。大厅展示武器不等于爆破对局中已经买到该武器。")
add("menu.training", "进入训练场", "训练场 进入 怎么 如何 哪里", "LobbyPanel.OnModeClicked / spec/gameplay-guide.md",
    "在大厅打开模式选择器，选择训练场即可进入训练场。")
add("menu.demolition", "进入爆破模式", "爆破 进入 怎么 如何 哪里", "LobbyPanel.OnEnterGameClicked / spec/gameplay-guide.md",
    "在大厅选择爆破模式，再点击进入游戏打开部署面板，可组队匹配或加入自定义房间。")
add("demolition.win", "爆破获胜条件", "爆破 胜利 获胜 几局 半场 换边 平局 加时", "spec/gameplay-guide.md / spec/demolition-mode.md",
    "爆破为5对5；每回合一条命。进攻方安装C4并引爆获胜；防守方拆除C4，或在未安装时拖到回合结束获胜。未安装时全灭对方可获胜；已安装后即便进攻方全灭，防守方仍需拆弹。第12回合后换边，先赢13回合获胜，12比12平局；当前没有加时和排位赛季。")

result = {"facts": facts, "documentHashes": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in (gameplay, ui, "spec/demolition-mode.md")}}
parser = argparse.ArgumentParser(description="Generate a reviewable guide candidate from docs; preserve web-edited knowledge.")
parser.add_argument("--initialize", action="store_true", help="Create source and Unity copy only when no editable source exists")
args = parser.parse_args()
source = ROOT / "GConfig/AssistantGuide.json"
if args.initialize:
    if source.exists():
        raise SystemExit("GConfig/AssistantGuide.json already exists; use the web editor. No files overwritten.")
    outputs = [source, ROOT / "Assets/Resources/Config/AssistantGuide.json"]
else:
    outputs = [ROOT / ".build-check/assistant-guide-from-docs.json"]
for output in outputs:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ASSISTANT_GUIDE_CANDIDATE: {len(facts)} topics -> {output}")
