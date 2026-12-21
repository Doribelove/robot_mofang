# 魔方机器人

7 秒完成识别、解算与实体魔方还原，获 2024 年中国高校智能机器人创意大赛国家级二等奖，总排名 9/55。

[实物图集与结构设计](https://doribelove.github.io/projects/#cube-gallery) · [三段实机测试](https://doribelove.github.io/projects/#cube-tests) · [比赛与完整演示](https://doribelove.github.io/projects/#cube) · [B 站视频](https://www.bilibili.com/video/BV1haNg6fE5s/)

一套使用四路视觉识别、Two-Phase 魔方求解和双臂协同执行的实体魔方机器人程序。
该系统已完成从图像采集、状态识别、公式求解、机械动作优化到 ODrive/Arduino 执行的完整流程，
当前仓库以 2024 年更新的“按键夹”版本作为正式版本。

## 一条命令看双臂怎么还原魔方

装好 Docker，运行 [Robot Mofang](https://github.com/Doribelove/robot_mofang/pkgs/container/robot-mofang) 的内置示例。镜像支持 Linux amd64 和 arm64，求解表已随镜像打包。

```bash
docker run --rm ghcr.io/doribelove/robot-mofang
```

程序从 `R U2 F' L D2 B R' U` 开始，计算复原公式，再用 [双臂动作表](src/jixiecost.py) 规划换手和转腕。这个示例有 8 步转面，合并后从 71 条指令减到 38 条。程序逐条回放指令，核对转动的面和方向，最后在终端并排显示打乱和复原后的六面展开图。

想看哪只手在转面、哪只手松开后回位，可以导出离线回放页。用浏览器打开生成的 `cube.html`，拖动进度条或按左右方向键逐步查看。

```bash
docker run --rm ghcr.io/doribelove/robot-mofang --html > cube.html
```

<details>
<summary>自定义打乱、输入 54 个面贴、导出 JSON</summary>

```bash
docker run --rm ghcr.io/doribelove/robot-mofang --scramble "R U R' U' F2" --steps
docker run --rm ghcr.io/doribelove/robot-mofang --facelets DRLUUBFBRBLURRLRUBLRDDFDLFUFUFFDBRDUBRUFLLFDDBFLUBLRBD --json
```

`--scramble` 接受以空格分隔的转法。`--facelets` 按上、右、前、下、左、后（URFDLB）的顺序输入，面对每一面逐行读取。两种输入都可搭配 `--steps`、`--json` 或 `--html`。已复原的魔方返回零条指令。

离线版本调用 [Kociemba 1.2.1](https://pypi.org/project/kociemba/1.2.1/) 的独立命令行求解器，源码和许可文件位于镜像的 `/usr/share/doc/kociemba/`。本地构建可在仓库根目录执行 `docker build -t robot-mofang .`。

</details>

## 实物与演示

![整机结构与硬件集成：双臂夹爪、相机与驱动控制](https://doribelove.github.io/media/cube-hardware-overview.jpg)

| 双臂执行机构 | 结构建模与尺寸设计 |
| --- | --- |
| ![双臂执行机构](https://doribelove.github.io/media/cube-dual-arm-assembly.jpg) | ![双臂与夹爪结构建模](https://doribelove.github.io/media/cube-arm-cad.png) |

实机视频展示双臂协同转面、夹爪转动与取放、整机实测与计时。
[打开视频图集](https://doribelove.github.io/projects/#cube-tests)。

## 在电脑上拆一遍 R U

先拧右面，再拧顶面。看视频时有个小细节很容易漏掉，右腕先转了 90°，紧接着又转了回来。魔方怎么没跟着转回去？

在仓库根目录用 Python 3.7 或更高版本运行下面两条命令。脚本只用标准库，直接读取机器人的动作表。

```bash
python tools/trace_moves.py R U
python tools/trace_moves.py R U --before
```

```text
Grips:  R1 r1
Before: tz5 zd3 fw1 tz6 zb3 fw3  (20)
After:  tz5 zd3 ft16 zb3  (11)
```

看第 2 条和第 5 条。第一次转动时右爪还夹着魔方。到第 4 条 `RH open`，右爪已经松开，第 5 条回去的就只有手腕了。

再看两个动作组的交界处。程序把 `fw1 tz6` 合并为 `ft16`，省下 6 条指令。末尾的 `fw3` 也省了 3 条，最后交给执行函数的列表就剩下 11 条。换成 `R D` 试试，看看哪一段还在。

[离线脚本](tools/trace_moves.py) · [动作表与合并规则](src/jixiecost.py) · [执行与收尾回位](src/moving.py)

## 实机运行准备

> **安全警告**：程序会在初始化时进行 ODrive 编码器索引搜索，并驱动双臂、夹爪和电磁/气动机构。
> 首次部署必须空载、限速并配备可触及的硬件急停。不要仅依赖终端中断保证安全。

![魔方公式与机械定义](docs/assets/cube-notation.png)

## 工作流程

1. 四路摄像头同时采集魔方六个面。
2. OpenCV 根据固定采样点和颜色阈值生成 54 位状态字符串。
3. `RubikTwoPhase` 计算复原公式。
4. 机械代价算法重排动作并转换为左右腕、左右夹爪指令。
5. ODrive 控制双腕，Arduino 控制夹爪和辅助执行机构。

详细调用关系见 [系统架构](docs/architecture.md)，接线与首次上机检查见
[硬件部署](docs/hardware.md)。

## 目录结构

```text
.
├── src/                    # 当前正式 Python 程序
├── firmware/               # Arduino 正式固件和旧硬件固件
├── config/
│   ├── runtime.env.example # 运行设备配置示例
│   └── odrive/             # 比赛期间保存的 ODrive 参数快照
├── tools/                  # 视觉标点和硬件诊断脚本
├── docs/                   # 架构、硬件和坐标说明
├── legacy/                 # 自动夹旧版本和实验代码
└── requirements.txt        # Python 依赖
```

原项目中的 IDE 文件、字节码、运行截图、压缩备份和重复求解表已移出 Git 管理范围。
Two-Phase 数据由 `RubikTwoPhase` 在安装/首次运行时提供或生成，不再在多个目录重复提交。

## 环境要求

- Linux（程序使用 `/dev/ttyUSB*` 和 `/dev/video*` 设备）
- Python 3.7.x（比赛环境为 3.7.1）
- ODrive Python API `0.5.1.post0`
- Arduino CLI 或 Arduino IDE
- 四路 UVC 摄像头和可用图形桌面（程序会调用 `cv2.imshow`）

## 安装

```bash
python3.7 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`RubikTwoPhase` 首次导入可能生成较大的剪枝表，并耗时约半小时或更久；应在比赛运行前完成一次预热。

## 设备配置

先查看设备，再按实际路径导出配置：

```bash
ls -l /dev/ttyUSB* /dev/video*
cp config/runtime.env.example .env
# 编辑 .env 后加载；程序不会自动读取该文件
source .env
```

可配置项包括 Arduino 串口、波特率、ODrive 序列号及四路相机路径。若不设置，程序使用
`/dev/ttyUSB0`、`115200` 和 `/dev/video2,4,6,8`。

## 运行

上机前先完成 [首次上机检查](docs/hardware.md#首次上机检查)，并核对 Arduino 固件协议。

```bash
source .venv/bin/activate
source .env
python src/main.py
```

操作顺序：

1. 启动后等待 ODrive 连接和双轴标定完成。
2. 放入魔方，用手合拢双爪；此时遮住色块，避免提前触发识别。
3. 确认人员离开运动范围后按 Enter。
4. 移开遮挡，程序识别魔方并自动执行复原。
5. 按终端提示确认，释放夹爪并结束流程。

## 软件侧检查

不连接硬件时不要运行 `src/main.py`。可执行语法检查：

```bash
python -m compileall -q src tools
```

纯求解器预热/检查：

```bash
python -c "import twophase.solver as s; print(s.solve('UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB', 0, 1))"
```

## 二次开发

- 调整相机或光照：重新标定 `src/vision_.py` 中的采样坐标和 BGR 阈值。
- 调整机械速度：先备份 ODrive 参数，再修改 `src/hardware.py` 的加速度、速度增益和标定角。
- 修改串口协议：必须同步修改 `src/hardware.py` 与 Arduino 固件，并逐条台架验证。
- 正式入口只维护 `src/`；`legacy/` 不应直接复制回正式流程。

## 开源说明

仓库暂未添加许可证。在选择并添加 `LICENSE` 前，默认保留全部权利；公开到 GitHub 后，
其他人可以阅读代码，但不能据此推定获得复制、修改或再分发授权。
