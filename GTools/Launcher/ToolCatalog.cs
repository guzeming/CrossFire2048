namespace OperationBlacktide.Launcher;

public sealed record ToolItem(string Name, string Description, string Kind, string File, string Argument = "", bool UsesUnity = false);

public static class ToolCatalog
{
    public static IReadOnlyList<ToolItem> All { get; } = new[]
    {
        new ToolItem("目录与程序集", "检查模块边界、装备资源和场景脚本引用。", "构建", "verify-architecture.ps1", UsesUnity: true),
        new ToolItem("构建游戏客户端", "生成可独立运行的 Windows 客户端，输出到 Builds/Client。", "构建", "build-battle.ps1", "Client", true),
        new ToolItem("构建无窗口战斗服", "生成本机开发使用的 Unity 战斗服务器。", "构建", "build-battle.ps1", "Server", true),
        new ToolItem("构建爆破战斗服", "爆破匹配和开房会为每局自动启动独立服务器。", "构建", "build-battle.ps1", "Demolition", true),
        new ToolItem("构建 Dedicated Server", "需要当前 Unity 安装对应的 Dedicated Server 构建模块。", "构建", "build-battle.ps1", "Dedicated", true),
        new ToolItem("构建账号服务器", "编译 .NET 账号与入房服务。", "构建", "GServer/OperationBlacktide.Server", "dotnet"),
        new ToolItem("构建日志查看器", "编译服务器实时日志桌面工具。", "构建", "GTools/LogViewer", "dotnet"),
        new ToolItem("网页数据配置", "打开武器与玩法配置工作台；自动启动或复用本机配置服务。", "工具", "GameConfigEditor/manage.ps1", "Open"),
        new ToolItem("日志读取自检", "检查半行、UTF-8 分片、文件滚动与坏行。", "工具", "viewer", "self-test")
    };
}
