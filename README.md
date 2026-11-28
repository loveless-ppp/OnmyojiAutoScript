<div align="center">

# 不知火小助手

**OnmyojiAutoScript · MuMu 模拟器桌面客户端魔改版**

<img alt="python" src="https://img.shields.io/badge/python-3.10-%233776AB?logo=python">
<img alt="platform" src="https://img.shields.io/badge/platform-Windows-blueviolet">
<img alt="license" src="https://img.shields.io/badge/license-GPL--3.0-blue">

</div>

---

## 这是什么

这是 [OnmyojiAutoScript](https://github.com/runhey/OnmyojiAutoScript)（作者 **runhey**）的一个**个人魔改分支**，基于 [nearaura/OnmyojiAutoScript](https://github.com/nearaura/OnmyojiAutoScript) 的 `dev` 分支继续修改。

原版针对官方 PC 客户端和多种模拟器，这个分支**只服务一个目标**：让脚本能在「**阴阳师-MuMu模拟器专版**」这个客户端上稳定跑起来，并且把日常操作简化成「双击一个图标 → 选副本 → 开始挂机」。

> 核心引擎、任务调度、OCR、战斗逻辑全部来自上游，这里只做客户端适配层和交互层的改动。

---

## 和原版的主要区别

### 1. 桌面模式适配（工作量最大的部分）

这个客户端的画面由 GPU/DWM 合成，和上游默认假设差异很大，逐个踩过来：

| 问题 | 处理 |
|---|---|
| 窗口 DC 的 `BitBlt` 只能抓到左上角一小块（1281×721 里只有 735×397 有内容） | 改为从**屏幕 DC** 按客户区屏幕坐标抓取，并加四角+中心五点遮挡检测 |
| 系统 DPI 175%，`GetClientRect` 返回逻辑像素 731×412 | 线程级 `SetThreadDpiAwarenessContext(PER_MONITOR_AWARE_V2)`，拿物理像素 1280×720 |
| 窗口被遮挡就抓到别的程序画面 | 截图前检查遮挡，必要时置顶 |
| `pythonw` 父进程下每个子进程弹一个黑控制台 | 统一走 `run_hidden()`（`CREATE_NO_WINDOW` + `STARTUPINFO`） |
| 窗口尺寸校准死循环（1308×788 ↔ 1309×789） | 容差 8px 直接跳过 resize |

### 2. 交互层：不知火小助手

上游是 Qt 的完整配置界面（400+ 选项）。日常刷本用不上，所以新增了一个 tkinter 小工具：

```
pick_task.py      选择器：副本 / 层数 / 次数 / 每场体力 / 加成 / 防封
                  → 点「开始挂机」→ 同一窗口原地变成监控面板
                  → 关掉窗口 = 停止挂机
```

配套的启动链：

```
run_task.py       任务计划实际执行的脚本，读 _target.json 后只启用目标副本
run_script.py     worker 启动器（无控制台时 stdout 重定向到日志）
run_gui.py        原版 GUI 启动器（保留，桌面不再放入口）
```

### 3. 副本层面

- **英杰试炼**：上游只有一层入口，这里拆成**四个独立条目**（鬼兵演武 / 兵藏秘境 / 传承试炼 / 梦虚秘境）
  - 锁阵容图标在 MuMu 客户端识别不出来（实测 0.731 / 0.571，阈值 0.8）→ 加「都找不到就跳过」的容错
  - 场次统计按「任务名分段累加」，自愈重启不归零
- **御魂加成**：上游模板是蓝绿菱形，MuMu 客户端是蓝绿卡片+骷髅 → 按实际画面重做 `gb_soul.png`
- **探索页入口**：探索灯笼、英杰试炼、式神录三个图标全部按实际客户端重做
- **超鬼王**：入口改为庭院传送门 + 两段式导航

### 4. 稳定性

- **Restart 不再无条件杀进程**：原逻辑只要进程在就杀，但游戏冷启动要经历 加载页 → 登录页 → 开场CG（可能超过两分钟），期间"进程在、窗口没就绪"是正常的 → 改成窗口在就复用、进程在没窗口最多等 180 秒
- **登录确认容错**：式神录图标识别不到时不再反复点「展开卷轴」死循环
- **任务调度**：`success_interval` / `failure_interval` 可设 0，支持连续刷而不是"每天一次"
- **`start()` 异常保护**：pythonw 下不再静默消失，出错写 `log/pick_task_error.txt` 并弹框

---

## 快速开始

### 环境

- Windows 10/11
- Python 3.10
- 游戏客户端：**阴阳师-MuMu模拟器专版**（窗口标题必须是这个，否则大部分识别会失败）

### 安装

```bat
git clone <本仓库地址> D:\OnmyojiAutoScript
cd /d D:\OnmyojiAutoScript
pip install -r requirements.txt
```

然后注册两个计划任务（需要管理员权限）：

```bat
register_tasks.bat
```

### 使用

```
1. 打开游戏，进到庭院主界面
2. 双击桌面「不知火小助手」
3. 选副本 / 层数 / 次数 / 每场体力
4. 点「开始挂机」
5. 关掉监控窗口 = 停止挂机
```

游戏必须**窗口模式**，挂机时不能最小化（可以被遮挡，但遮挡过多会被自动置顶）。

---

## 目录说明

```
pick_task.py              不知火小助手（选择器 + 监控面板）
run_task.py               任务计划执行入口
run_script.py             worker 启动器
register_tasks.bat        注册 OAS-Run / OAS-Gui 计划任务
repair_paths.py           项目搬家后修复路径引用（改了目录名就跑一次）

module/device/            设备层，桌面模式的适配都在这里
  method/desktop_impl.py    窗口绑定、校准、启动
  method/windows_impl.py    截图（DPI 感知 + 屏幕 DC + 遮挡检测）
tasks/HeroTest/           英杰试炼（改动最多的任务）
tasks/GameUi/             页面定义与导航
tasks/Component/GeneralBuff/  加成面板（御魂/金币/经验）
```

---

## 已知限制

- **只测过 MuMu 模拟器专版**。换客户端或换模拟器，模板匹配大概率失败 —— 这不是 bug，是图标长得不一样
- **英杰试炼的四层只有「传承试炼」实测跑通**（45 秒一把）。其余三层入口能进，战斗流程未逐个验证
- **平安奇谭没有自动刷**：上游只留了页面定义，没有任务实现
- **原版 Qt GUI 不保证可用**：本分支删了 PySide6 的依赖路径（绿色版），`run_gui.py` 需要自行 `pip install PySide6==6.4.3` 且补齐 `fluentui.dll`

---

## 上游与许可

- 上游仓库：[runhey/OnmyojiAutoScript](https://github.com/runhey/OnmyojiAutoScript)
- 当前基础：[nearaura/OnmyojiAutoScript](https://github.com/nearaura/OnmyojiAutoScript)（runhey 账号受限期间的备份仓库）
- 国内镜像：[gitcode](https://gitcode.com/OnmyojiAutoScript/OnmyojiAutoScript) / [gitee](https://gitee.com/runheng/OnmyojiAutoScript)
- 上游文档：[www.onmyojiautoscript.cn](https://www.onmyojiautoscript.cn/)
- 上游 README 原文保留在本仓库的 `dev` 分支

**许可证**：GNU General Public License v3.0（继承上游）

**声明**：本软件开源免费，仅供学习交流。原项目版权归 runhey 及所有贡献者所有，本分支仅为本地适配的个人改动。使用本软件产生的所有问题与原项目及开发者团队无关。

---

<div align="center">

本分支的上游同源：OAS 基于 [AzurLaneAutoScript](https://github.com/LmeSzinc/AzurLaneAutoScript) 开发

</div>
