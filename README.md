# YeYing · 夜影

夜影是一个用独立玩家身份进入 Minecraft Java 版的中文玩伴。你照常用 PCL 玩，他用 Mineflayer 在后台连接同一个世界，无需第二个游戏窗口，也不接管键鼠。

**当前范围**　Windows、本机 Java 1.21.4 离线测试服、一个搭档和一个夜影。尚未接入微软正版认证。请勿把离线服开放到公网或局域网，玩家名可以被冒用。

## 夜影会怎样和你玩

夜影话少，有主见，喜欢把关心藏在顺手做的小事里。游戏里有两种实现方式。

| 你做的事 | 本地规则 |
| --- | --- |
| 说「我饿了」 | 状态安全且空闲时，先查牛排、面包、烤马铃薯、烤鸡肉和苹果。找到就报一叠的实际数量，问要留几个。不会自动扔出去。没找到再交给模型。 |
| 说「谢啦」 | 安全空闲时简短回应。在六格内且没有寻路时会轻蹲一下。45 秒内不重复，战斗时略过。 |
| 说「这次我来」「我自己来」「先别帮忙」 | 清掉待处理的搭档消息，丢弃还没返回的旧决策，转交停止命令。自保等后台模式仍可能工作。 |
| 分头行动后回来 | 见过面后离开 24 格以外或离开加载范围至少 90 秒，再进入六格内，安全空闲时才打招呼。冷却十分钟，默认关闭闲时盯人。 |

其余对话交给本机登录的 Codex。角色设定引导他根据真实经历接梗，遇险先报重点，任务失败说清卡在哪里。模型有时会误解，请用背包、位置和实际结果核对。没有接入画面识别。

## 首次运行

准备 Git、Node.js 和 npm（开发环境 Node 24）、带 Tk 的 Python 3.11+，以及已登录、可从命令行调用的 codex.exe。请自备游戏和服务端，在备份世界中测试。PowerShell 中执行以下命令。

~~~powershell
git clone https://github.com/wxambition/YeYing.git
Set-Location YeYing
.\install.ps1
python configure.py --bot DemoBot --leader DemoPlayer
.\control.cmd
~~~

1. 将 DemoBot 换成夜影的独立玩家名，DemoPlayer 换成你的游戏名。两个名字必须不同。安装脚本会下载固定版本的 Mindcraft，应用本项目补丁，再按锁文件安装依赖和上游补丁。
2. 自备的测试服在 server.properties 中设置以下三行，重启后用自己的客户端连接 127.0.0.1:25576。请先退出夜影旧版 PCL 窗口。内部 MindServer 还会占用 18476 端口。
   ~~~properties
   server-ip=127.0.0.1
   server-port=25576
   online-mode=false
   ~~~
3. 面板点「夜影上线」，等待状态更新。按 T 发 !stats 或 !inventory 检查连接，再试「夜影，跟我走」「看看附近有没有橡木」「帮我砍三块橡木原木」。普通聊天会被同服玩家看到。只接受已配置搭档的玩家聊天。
4. 用 !stop 停当前任务。要彻底停止请点「急停并让夜影下线」或运行 STOP.cmd。关面板会关语音，夜影仍可在线。连接失败先看 runtime/mf.log、两个端口和玩家名。

### 可选语音和教导

首次安装可以改用 `.\install.ps1 -Voice`，已安装也可补跑。会额外下载 Python 依赖和 SenseVoice 模型。准备麦克风和 Windows 中文语音，在面板开启语音，按住 F8 说话，松开识别。识别可能有误，文本能触发游戏动作。语音输入后两分钟内回复走本地朗读，收到搭档文字消息会切回文字。

识别与合成在本机完成。对话、游戏观察、识别后的文字和保存的教导可能随请求发给 Codex，消耗运行者自己的登录额度。仓库不附账号或密钥。面板「保存教导」用于补充长期偏好，模型读取 runtime/lessons.txt 前 800 个字符。不要写入秘密，也不要分享 runtime 下的日志、历史和配置。

## 实现与扩展

- [角色卡](characters/yeying.json) 的 identity、speech、decisions 影响模型判断。social 定义触发条件、间隔和台词，modes 控制自保、脱困、自卫、捡物等行为。默认关闭主动狩猎和主动攻击。
- [社交逻辑](mindcraft/personality.mjs) 与 [游戏事件](mindcraft/yeying_io.js) 处理距离、状态、背包及语音。[模型适配](mindcraft/yeying.js) 调用 Codex CLI。[面板](app/mf.py) 管理上下线和状态。
- [启动配置](mindcraft/launch.js) 和 [上游改动](mindcraft/upstream.patch) 接入 Mindcraft 的命令选择和执行。可尝试寻路、跟随、挖掘、放置、合成、装备、吃东西、收纳、攻击动物或怪物。结果受地形、材料、工具和寻路影响，未逐项实机验证。禁用动态写代码、作弊模式和视觉。游戏动作仍能改变世界。
- 要添加第二种性格，可复制角色卡为 characters/chiliao.json，改写角色、台词和行为，在 PowerShell 设置 `$env:YEYING_ROLE='chiliao'` 后重新运行 control.cmd。换角色前先下线，用 configure.py 分配独立玩家名。历史按玩家名存放在 runtime/mindcraft-ref/bots 下，教导文件共用。当前只支持单实例切换。
- 开发检查可运行 `node --test test-personality.mjs`（安装后）和 `python -m unittest discover -s app`。修改 mindcraft 下的适配文件后需重新部署到运行目录。若安装检测到旧补丁冲突，请备份 runtime 并在新目录安装。
- [旧版 PCL 双客户端说明](PCL.md) 供保留 Fabric 桥接的用户使用，入口为 pcl-control.cmd。两种模式请分开运行。

## 开源来源与致谢

- 基于 [Mindcraft 固定提交](https://github.com/mindcraft-bots/mindcraft/tree/a678dd2a9a63a701b5b6de41af6f2fc021310947) 的智能体、技能、命令和依赖补丁二次开发，保留 [MIT 声明](mindcraft/LICENSE)。本仓库维护角色、中文交互、本机控制和适配补丁。
- [Mineflayer](https://github.com/PrismarineJS/mineflayer) 提供玩家客户端，[协议](https://github.com/PrismarineJS/node-minecraft-protocol)、[游戏数据](https://github.com/PrismarineJS/minecraft-data)、[物理](https://github.com/PrismarineJS/prismarine-physics) 和 [寻路](https://github.com/PrismarineJS/mineflayer-pathfinder) 支撑行动。战斗和采集使用 [mineflayer-pvp](https://github.com/PrismarineJS/mineflayer-pvp) 与 [mineflayer-collectblock](https://github.com/PrismarineJS/mineflayer-collectblock)。完整版本见 [依赖锁](mindcraft/package-lock.json)。
- [Codex CLI](https://github.com/openai/codex) 负责推理。[sounddevice](https://github.com/spatialaudio/python-sounddevice) 采音，[sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 运行 [SenseVoice](https://github.com/FunAudioLLM/SenseVoice)，Windows 系统语音负责朗读。
- 旧客户端基于 [Fabric](https://fabricmc.net/) 和 [Yarn](https://github.com/FabricMC/yarn)。各依赖、模型与游戏遵循各自许可。
