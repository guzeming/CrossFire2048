# niko 可选本地 AI 组件

Windows x64：Unity 麦克风 → sherpa-onnx 中文流式识别 → llama.cpp / Qwen2.5-1.5B-Instruct Q4_K_M → Windows 中文离线语音。

## 玩家流程

设置 → AI 助手默认关闭。设置页根据随游戏携带的清单显示组件版本、下载大小和安装大小，下载时显示真实的已下载字节、总大小、百分比和速度。玩家点击下载，关闭设置或切换游戏场景后继续在后台下载；可暂停、续传，退出游戏也保留断点。下载完毕校验整个 ZIP 和每个文件，在独立版本目录安装成功后才允许启用。安装成功清理 ZIP 缓存，不长期占用两份空间。

下载完成不会自动打开助手。开启并保存后，在大厅按 T 开始说话，实时显示双方字幕和随实际音频变化的声纹。再次按 T 可提交或打断。大厅左下角 Enter 打开聊天，在 AI · niko 频道直接输入文字；文字默认静音，不依赖麦克风或系统中文语音。关闭并保存会释放麦克风、播放与模型进程，保留已安装组件；现有项目根目录的本地安装仍可直接复用。

下载未完成时可以继续使用游戏已有功能；AI 对话需要整套组件安装完成。当前是后台可选组件下载的基础设施，不是地图/贴图等游戏资源的流式加载。

## 生成整套组件

开发机首次准备模型可运行 `setup.ps1`，它从原厂固定发布地址下载开发用依赖。玩家的下载流程不会访问这些原厂地址。

```powershell
powershell -ExecutionPolicy Bypass -File GTools/LocalAssistant/package.ps1 -Version 1.2.0
```

需要 .NET 8 SDK 和已准备好的 `LocalAssistant/`。脚本编译运行程序到开发机的 `hosts/<版本>/`，避免覆盖正在运行的旧程序，再以包内 `host/` 目录和 `llama/`、语音识别模型、`dialogue.gguf` 一起封装 ZIP，排除下载缓存、测试录音和调试符号。Windows 自带的中文语音组件不包含在 ZIP 中；玩家未安装时会提示系统语音缺失。

输出在 `Builds/OptionalContent/ai-voice/<版本>/`：

- `blacktide-ai-voice-win-x64-<版本>.zip`：可发布整套组件包，当前约 1.20 GB。
- `manifest.json`：版本、平台、准确字节数、ZIP SHA-256、逐文件大小和 SHA-256，安装后约 1.34 GB。
- `README.txt`：发布说明。

脚本同步小清单到 `Assets/Resources/Config/AssistantPackage.json`，供游戏离线显示大小和校验下载。输出目录非空时拒绝覆盖，发布新内容使用新版本。`Builds/` 与 `LocalAssistant/` 不进 Git；清单和下载源配置随代码提交。发布组件时一并保留上游许可证与第三方声明。

## 下载地址稍后配置

当前 `Assets/Resources/Config/OptionalContentSource.json` 的 `baseUrl` 留空。没有配置地址时，未安装玩家看到“尚未发布”，游戏不会回退到模型原厂网站，也不会开始无效下载。

将整套 ZIP 和清单上传到自己的静态存储、Releases 或 CDN 后，在此配置填入包含 ZIP 的 HTTPS 目录地址（不含 ZIP 文件名）。文件名来自清单，最终地址为 `baseUrl/<archiveFile>`。服务器应直接返回文件，并支持 HTTP Range 以便断点续传；忽略 Range 时客户端会从头重下而不拼接错误数据。仅本机测试允许 HTTP 回环地址。

`bytesPerSecondLimit` 为后台下载限速，默认 4,194,304 字节/秒，0 表示不限速。当前配置随游戏构建发布，变更下载地址或组件清单后需重新构建游戏；暂未实现远端清单热更新。

## 安装与基础包

Unity 客户端只带清单、源配置和下载代码，不再复制原来的约 97 MB `AssistantRuntime`，也不包含模型。构建前会检查清单；复用含旧 `AssistantRuntime/` 的发行目录会报错，改用新输出目录即可。

玩家安装在 `Application.persistentDataPath/LocalAssistant/ai-voice/<版本>-<校验前缀>/`，同目录包含匹配的 host。后台下载缓存在 `LocalAssistant/downloads/`。安装完成之前不会将暂存文件视为可用组件，旧版本目录不被覆盖。首次安装临时需要容纳 ZIP 加解压后的文件，约 2.54 GB；安装成功后 ZIP 缓存被清理。

最近四轮对话仅在进程内存中；不会保存玩家录音、字幕或对话。模型服务只绑定 127.0.0.1，下载组件时访问配置的发布地址；对话不走云端 API。

## 检查

- `dotnet run --project Tests/Tools/LocalAssistantInstaller/LocalAssistantInstaller.Tests.csproj -c Release`：下载模块的暂停/Range 续传、忽略 Range、缓存、网络失败、完整包及逐文件校验、路径约束、版本隔离、限速与字节进度。使用小型内存 HTTP 夹具，不启动 Unity。
- `python Tests/Tools/verify_assistant_package.py`：检查生成的大包、嵌入清单和所有 ZIP 条目的大小及校验值，不运行游戏或语音模型。
- Unity 菜单 `OperationBlacktide/UI/Build Display Settings` 重建设置 prefab。遵循仓库约定，日常修改只做必要的编译与构建，不自动运行玩法、界面回归或测试客户端。

## 当前组成

组件 1.2.0 增加 niko 文字聊天：`text` 命令支持 `speak:false`，`ready` 声明 `textChatVersion:1`；同时保留游戏上下文协议。Unity 每轮传入资料、当前页面和配装，录音期间刷新变更；队伍与房间使用已同步响应，过期则标记未知。资料按问题选取；具体数据问题直接用游戏事实组织回答，闲聊调用模型。旧运行程序会提示更新，不能静默忽略上下文。详细范围与专项验证见 `spec/ai-assistant.md`。模型文件未变化，开发机直接复用现有模型。

通过本地配置工作台的「AI 助手知识」页面编辑 `GConfig/AssistantGuide.json`，保存并导出到 Unity 资源。文档变更后可运行 `python GTools/LocalAssistant/export-guide.py` 生成 `.build-check/assistant-guide-from-docs.json` 候选资料，审阅后在网页合并；脚本不会覆盖网页维护的内容。武器、规则和补给配置由运行时直接读取；没有把整份源码或账号凭据交给模型。

- sherpa-onnx 1.13.8，中文 streaming Zipformer small CTC INT8。
- Qwen2.5-1.5B-Instruct Q4_K_M，llama.cpp b11811 Vulkan。
- 自包含 .NET 8 Windows x64 运行程序。
- 已安装的 Windows 中文语音用于合成，系统语音自然度有限，识别也可能出现同音字错误。
