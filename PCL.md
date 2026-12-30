# YeYing · 夜影

在 Minecraft Java 版里按 **T**，跟另一个真实客户端里的玩家说话。你操作自己的角色，夜影用另一个账号进服。Python 后台把聊天和游戏观察交给 GPT，夜影客户端里的 Fabric 桥接负责走路、转头、采集和发言。两个窗口不需要共享鼠标键盘输入。

**实验版 · Windows · Minecraft Java 1.21.4 · 本机测试服**。仓库提供源码。游戏、账号、服务端、启动器和模型登录需要自行准备。

## 先看一个例子

> 夜影，砍一棵树，然后回来等我。

模型在模拟场景中为这句话返回了以下计划。

~~~json
{"action":"wood","next":["come","pause"],"reply":"好嘞，我去砍棵树，砍完就回来等你。"}
~~~

回复表示他打算做什么。后台会检查附近有没有合适的小树，对准树干、采集，再检查背包中的原木数量。确认增加后才开始返程，靠近到约三格时停下。如果没找到树、没捡到原木或找不到路，任务会中止并尝试在公屏说明情况。

## 这一版能做什么

| 你可以试试 | 实际行为和限制 |
| --- | --- |
| 「你觉得房子盖在哪儿好？」 | 用夜影账号在公屏回复。保留本次会话最近四轮上下文。 |
| 「跟着我」或「来我这儿等我」 | 前者持续跟随，后者到达后停下。寻路只考虑附近 9×9 的同高度可走格。 |
| 「你在附近逛逛」 | 在搭档附近活动，平滑调整朝向。陪伴模式离远了会跟上。 |
| 「砍一棵树」 | 每次一棵带树冠的小直干树。只接受明确的有限说法，示例见上文。装饰树也可能被选中，请在可采集区域测试。 |
| 「停下」或「急停」 | 单独发送时由本地程序优先处理。停下保留聊天，急停同时关闭聊天。 |
| 面板里的「教夜影」 | 保存可编辑的偏好。后台记录最近 500 条阶段和采集经历，根据以往靠近结果调整跟随时长。 |
| GPT 自主模式 | 单独开启，最多每五分钟请求一次两步计划，只在跟随、陪伴、休息中选择。聊天请求不受这个周期限制。 |

尚未实现通用挖矿、合成、建筑、通用战斗、语音、自动编写新技能或复杂地形导航。可以查配方不代表能操作工作台。当前版本限定本机地址，不支持公共服务器。

## 安装和第一次运行

准备 Windows、带 Tkinter 的 Python 3.11+、JDK 21，以及两个分开的 Java 版游戏实例。开发时使用 Fabric Loader 0.16.14 和 Fabric API 0.119.2+1.21.4。启动器可用 PCL。需要模型功能时，在本机登录 Codex，确保程序能找到支持 `codex exec` 的 `codex.exe`。普通跟随、陪伴和面板采集可独立运行。

1. 用 Git 获取仓库。在项目根目录打开 PowerShell，将示例玩家名替换为两个游戏内的实际名字。这里只需要名字，不要填写密码或令牌。

~~~powershell
git clone https://github.com/wxambition/YeYing.git
Set-Location YeYing
python configure.py --bot DemoBot --leader DemoPlayer
~~~

2. 用夜影实例的 Fabric Loader JAR 编译桥接。将下面的示例路径换成启动器实际使用的路径。构建脚本会运行两组 Java 模拟测试。

~~~powershell
.\client-bridge\build.ps1 -LoaderJar 'D:\Minecraft\.minecraft\libraries\net\fabricmc\fabric-loader\0.16.14\fabric-loader-0.16.14.jar'
~~~

3. 仅在夜影实例的 `mods` 里放入 Fabric API 和生成的 `build/yeying.jar`。把配置脚本打印的 `"-Dyeying.home=项目绝对路径"` 添加到该实例的 **JVM 参数**。路径指向仓库根目录。移动项目后要更新这个参数。更换玩家名请先退出后台和夜影客户端。
4. 准备本地 1.21.4 测试服，绑定 `127.0.0.1`，端口设为 `25576`。两个客户端都用 **127.0.0.1:25576** 进服。保留服务器身份验证，使用获授权的账号。建议先备份世界，在安全的平地测试。
5. 让夜影离开菜单并切到后台，自己操作搭档窗口。首次测试让两人相距约六格，保持满血、饱食并站在平地。双击 `pcl-control.cmd`，先点「跟随」再点「暂停」验证连接。
6. 点「开启 T 聊天」，切回自己的游戏窗口，按 T 发一句「夜影，过来等我」。聊天独立于 GPT 自主模式。紧急情况双击 `STOP.cmd`。**关闭面板不会结束后台。**

可选配方查询从 `server/versions/1.21.4/server-1.21.4.jar` 读取本地数据。缺少该文件时配方列表为空，其他功能仍可用。

## 代码怎么工作

~~~mermaid
flowchart LR
    A[搭档的普通公屏消息] --> B[夜影客户端 Fabric 桥接]
    B --> C[Python 消息过滤与观察]
    C --> D[Codex / GPT]
    D --> E[技能校验与任务队列]
    E --> F[本地寻路与动作控制]
    F --> B
    B --> G[游戏状态与背包变化]
    G --> E
~~~

- [Bridge.java](client-bridge/Bridge.java) 监听 Fabric 玩家聊天事件，按玩家资料筛选发送者，读取游戏状态，调用夜影客户端的原版聊天接口。动作按游戏刻更新，移动指令缺少续期时释放按键。
- [gamechat.py](app/gamechat.py) 处理聊天开关、会话、过期回复和本地停止口令。[gpt.py](app/gpt.py) 通过本机 Codex CLI 发起临时请求，使用 [chat.json](app/chat.json) 约束返回格式。
- [skills.py](app/skills.py) 定义可用技能。每个聊天计划最多三步，拒绝重复、越权采树和无法到达的后续步骤。模型返回的文本不会作为终端或游戏命令执行。
- [agent.py](app/agent.py) 负责约每 100 毫秒一次的本地控制循环。它根据位置、地形、生命值、饥饿值和窗口状态决定能否继续。移动要求夜影在后台且搭档在 24 格以内。
- [experience.py](app/experience.py) 管理 SQLite 经历和配方查询。[panel.py](app/panel.py) 提供本地面板。[room.py](app/room.py) 的文字问答只在面板里显示。

### 数据与权限

开启游戏聊天后，指定搭档发出的每条普通公屏消息都可能调用模型并消耗额度。请求可能包含最近对话、教学本、游戏观察、背包及配方。自主模式和面板问答还可能发送坐标及近期经历。游戏回复全服可见。不要在聊天或教学本里写入秘密。

玩家名本身不能证明身份。仅在可信本机环境使用，勿公开离线服。后台通过本地文件收发状态和指令，请限制项目目录的写入权限。`runtime/`、构建产物、存档和账号配置均由 Git 忽略。

## 验证和开发

~~~powershell
python -m unittest discover -s app
~~~

Python 测试覆盖消息过滤、任务切换、失败中止、采集、寻路和记忆。Java 构建测试使用模拟客户端验证聊天收发、转向、按键释放和超时。GPT 已用模拟玩家数据验证上述多步计划。**完整的双客户端公屏指令、采集、返程和最终回报仍待实机联调。**

## 参考与署名

- [Mindcraft](https://github.com/mindcraft-bots/mindcraft)（[MIT](https://github.com/mindcraft-bots/mindcraft/blob/main/LICENSE)）提供了设计参考，尤其是[技能命令](https://github.com/mindcraft-bots/mindcraft/blob/main/src/agent/commands/actions.js)和[动作管理](https://github.com/mindcraft-bots/mindcraft/blob/main/src/agent/action_manager.js)。本项目在 Python 中独立实现受限计划、结果检查与中止逻辑，使用 Fabric 驱动独立客户端，不依赖 Mindcraft 服务或其 JavaScript 运行时。
- [Mineflayer](https://github.com/PrismarineJS/mineflayer) 的 [physics.js](https://github.com/PrismarineJS/mineflayer/blob/master/lib/plugins/physics.js) 提供了转角差和限速逻辑。Java 移植部分保留 [MIT 许可与署名](client-bridge/Mineflayer-LICENSE.txt)，构建时一并打包。
- [Fabric API](https://github.com/FabricMC/fabric) 提供客户端事件。[Yarn](https://github.com/FabricMC/yarn) 用于核对 1.21.4 的方法和字段映射。更换游戏版本需重新核对这些映射。

第三方许可仅适用于相应部分。项目尚未为自有代码指定公开许可。

## 0.6.0 单目标猎牛（实验）

通过 T 发送「夜影，去杀一头牛然后回来」。请先在平地备份世界测试，让夜影手持合适的近战工具。仅选择十格内同层的未命名成年普通牛，不能辨别圈养关系。目标周围有其他生物时暂缓出手，避免误伤。失去目标、超时或未确认掉落物入包时停止。不会自动换武器。模拟测试通过，真实客户端战斗待验证。

近战流程移植自 [Mindcraft 的 attackNearest 和 attackEntity](https://github.com/mindcraft-bots/mindcraft/blob/a678dd2a9a63a701b5b6de41af6f2fc021310947/src/agent/library/skills.js#L1795)，保留 [MIT 许可](app/Mindcraft-LICENSE.txt)。Python 负责目标选择与追踪，Fabric 核验准星、目标 UUID 和冷却后调用原版攻击。
