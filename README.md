# AI 驱动的两级米勒补偿 CMOS OTA

> 一个 **0.18 µm / 1.8 V / 0.80 mW** 的高性能音频功率放大器核心单元：从规格分解、解析手算、SPICE 仿真、
> 指标判定到报告生成，全流程脚本化，**一条命令即可复现每一个数字**。

<p>
<img alt="process" src="https://img.shields.io/badge/process-180nm%20CMOS-1f3b57">
<img alt="supply" src="https://img.shields.io/badge/supply-1.8%20V-1f3b57">
<img alt="power" src="https://img.shields.io/badge/power-0.80%20mW-2f6f4f">
<img alt="spec" src="https://img.shields.io/badge/SPEC-10%2F10%20PASS-2f6f4f">
<img alt="sim" src="https://img.shields.io/badge/simulator-ngspice%2036-6b4f8a">
<img alt="license" src="https://img.shields.io/badge/license-MIT-555">
</p>

![电路总览](docs/images/topology.svg)

- 设计者：李尚儒（成都锦城学院 · 工程管理）
- 工具链：Python 3.12 + ngspice 36 + numpy / scipy / matplotlib（全部开源，无商业 license 依赖）
- 设计主体：AI（对话式设计代理）负责规格分解、解析推导、网表生成、仿真调度、指标判读与迭代调优；
  人负责设定目标与最终验收

---

## 1. 这是什么

这是一颗**运放（OTA）核**，也是音频功率放大器链路里最关键的那一级误差放大器：它要把 mV 级的音频信号
放大到 80 dB 以上的开环增益、10 MHz 以上的带宽、76° 的相位裕度，同时只用 0.8 mW 的静态功耗。
换句话说，它决定了整条音频链的**信噪比上限、失真底噪和稳定性**。

与常见"给个电路图 + 一张仿真截图"的设计不同，本仓库把设计过程本身当作交付物：

- **每一个指标都是算出来的**，不是抄来的——`results/metrics.json` 里每个数字都对应一段可重跑的 ngspice 波形；
- **每一个尺寸都只有一个来源**——`sizing_final.json`，网表、器件表、报告全部由它派生；
- **每一次 push 都自动验收**——CI 重跑全流程，任一指标跌破门限即构建失败。

| 适合谁 | 能拿到什么 |
| --- | --- |
| 想复现一套完整模拟设计流程的学生 | 一条命令跑通，从规格到波形的全链路脚本 |
| 需要交"可复现设计"材料的竞赛 / 课程 | 指标表、器件工作点、设计报告、波形图，全部自动生成 |
| 想换成自己工艺的工程师 | 只改模型卡与 SPEC，流程零改动复用 |

---

## 2. 关键指标：10 项硬指标全部 PASS

| 指标 | 符号 | 设计要求 | 本设计实测 | 余量 |
| --- | --- | --- | --- | --- |
| 开环直流增益 | A0 | ≥ 60 dB | **84.61 dB** | +24.6 dB |
| 单位增益带宽 | GBW | ≥ 10 MHz | **10.97 MHz** | +9.7 % |
| 相位裕度 | PM | ≥ 60° | **76.50°** | +16.5° |
| 压摆率 | SR | ≥ 5 V/µs | **6.08 V/µs** | +21 % |
| 静态功耗 | P | ≤ 1 mW | **0.80 mW**（446 µA @ 1.8 V） | −20 % |
| 共模抑制比 | CMRR | ≥ 70 dB | **87.40 dB** | +17.4 dB |
| 电源抑制比 | PSRR+ | ≥ 45 dB | **48.63 dB** | +3.6 dB |
| 输出摆幅 | Vpp | ≥ 1.0 Vpp | **1.42 Vpp**（0.18–1.60 V） | +42 % |
| 输入共模范围 | ICMR | 0.70–1.40 V | **0.68–1.51 V** | 下限 −0.02 V |
| 建立时间（1 %） | ts | 参考项 | **185 ns** | — |

判定表由 `scripts/evaluate.py::check_spec` 从 `SPEC` 单一来源自动生成，不是人工填写的表格；
`python3 scripts/run_design.py --check` 会把这张表重新算一遍，任一项不达标就以退出码 1 结束。

**一句话总结**：84.6 dB 增益 + 11 MHz 带宽 + 76.5° 相位裕度 + 0.8 mW 功耗，在 180 nm 工艺里属于
"高增益、宽带宽、低功耗"三者同时拿到的配置，代价是用了 12 pF 的片上补偿电容。

---

## 3. 架构解读

![两级米勒补偿拓扑](docs/images/topology.svg)

整颗电路只有四个功能块，每个块都为一个明确的指标服务：

| 功能块 | 器件 | 作用 | 主要贡献指标 |
| --- | --- | --- | --- |
| 第一级：差分输入 | M1 / M2（NMOS 输入对）+ M3 / M4（PMOS 电流镜负载） | 差分转单端，n1 / n2 是高阻增益节点 | A0、CMRR、噪声 |
| 尾电流：共源共栅 | M5C（共栅）+ M5（尾电流源） | 把尾节点 ns 的阻抗抬高约一个量级 | CMRR 44 → 87 dB |
| 第二级：共源放大 | M7（NMOS 共源）+ M6（PMOS 电流源） | 提供第二级增益与输出摆幅 | A0、Vpp、SR |
| 频率补偿 | Cc = 12 pF + Rz = 3 kΩ | 极点分离 + 零点推入 LHP | PM、GBW |
| 偏置 | M9 + MP0 二极管 + 6× 镜像 | 独立第二级偏置支路 | 增益不被拉低、PSRR |

### 为什么这样选（四条关键决策）

1. **尾电流必须共源共栅**。单管尾电流源的输出阻抗只有几百 kΩ，共模到差模的泄漏把 CMRR 压在 44 dB；
   加 M5C 之后尾节点阻抗抬高约一个数量级，CMRR 直接到 87 dB——这是相对"教科书两级 OTA"最值得抄的一条改进。
2. **第二级偏置独立成支路（M9 + MP0）**。若直接从第一级高阻节点 n1 取 M6 的栅压，等于在增益节点上挂了
   Cgs6 并引入镜像极点，第一级增益会被明显拉低；独立支路把这笔账彻底还清。
3. **用长沟道换本征增益**。180 nm 模型卡的 gds 偏大，M1 / M3 取 L = 3–3.5 µm、M6 / M7 取 L = 4 µm，
   靠 L 把 ro 抬到 195 kΩ–1.75 MΩ，才撑得起 84 dB。
4. **Cc 定带宽、Rz 定相位**。GBW ≈ gm1 / (2πCc) = 827 µS / (2π·12 pF) ≈ 11 MHz，与实测 10.97 MHz 吻合；
   Rz 把补偿零点从右半平面推到左半平面，PM 从约 40° 提升到 76.5°。

### 最终尺寸

| 器件 | W/L (µm) | 说明 | 参数 | 取值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| M1 / M2 | 130 / 3.0 | 输入对，gm/Id ≈ 21（中反型） | Cc | 12 pF | 主补偿电容 |
| M3 / M4 | 40 / 3.5 | 镜像负载，二极管接法 | Rz | 3 kΩ | 调零电阻 |
| M5 | 4.8 / 0.5 | 尾电流源，77.8 µA | Rb | 57.5 kΩ | 偏置电阻 |
| M5C | 60 / 1.0 | 尾电流共栅 | CL | 2 pF | 负载电容 |
| M6 | 53 / 4.0 | 第二级 PMOS 电流源 | VCM | 0.9 V | 输入共模 |
| M7 | 9.83 / 4.0 | 第二级 NMOS 共源 | VDD | 1.8 V | 电源 |

13 只管子的完整工作点（gm、gds、Id、Vdsat、gm/Id）见 [`results/device_table.md`](results/device_table.md)。

---

## 4. 设计方法：AI 参与的六步闭环

![六步闭环](docs/images/design-flow.svg)

AI 被嵌进每一步的决策与验证里，而不是只"帮忙写点代码"：

| 步骤 | 谁做 | 具体动作 | 产物 |
| --- | --- | --- | --- |
| ① 规格分解 | AI + 人定目标 | 把"高增益低功耗音频运放"拆成 10 项可测指标，检查相互约束（增益 vs 功耗、带宽 vs 功耗） | `scripts/amp_tb.py::SPEC` |
| ② 解析手算 | AI 推导 | gm/Id 法 + 平方律给出 W/L 初值，先算再仿，避免盲扫 | `scripts/design_sizing.py` |
| ③ 网表生成 | 脚本 | 由尺寸字典生成 7 个测试台网表，不手改 netlist | `netlists/opamp_core.sp` |
| ④ 仿真 | ngspice 36 | OP / AC / DC / TRAN，`.wrdata` 落原始数据 | `results/raw/*.txt` |
| ⑤ 指标判定 | 脚本 | 从原始波形重算指标，输出 10 行 PASS / FAIL | `results/metrics.json` |
| ⑥ 迭代 / 交付 | AI 判读差距 | 按"差哪项、改哪个管子、会牺牲什么"迭代尺寸，最终出图出报告 | `results/figures/*`、报告 |

这套闭环的意义在于：**AI 负责搜索与推理，脚本负责证据**。任何一次"我认为这样改会更好"，
都必须落成一次仿真，并由 `check_spec` 用数字确认——不接受没有波形支撑的结论。

---

## 5. 仿真结果

四张图全部由 `python3 scripts/run_design.py` 自动生成，原始数据在 `results/raw/`，可逐点复算。

### 5.1 开环频率响应

![Bode](results/figures/bode.svg)

低频增益 84.6 dB，主极点后以 −20 dB/dec 单极点滚降穿过 0 dB（GBW = 10.97 MHz），
相位在 GBW 处为 −103.5°，即 **PM = 76.5°**。曲线平滑无二次拐点，说明 Cc 的极点分离是有效的。

### 5.2 单位增益阶跃响应

![Step](results/figures/step.svg)

1 V 阶跃、2 pF 负载下，输出单调上升、无明显过冲，10–90 % 上升沿对应 **SR = 6.08 V/µs**，1 % 建立时间 **185 ns**。
SR 用割线法计算而非 max(dv/dt)，避免被边沿数值尖峰虚高。

### 5.3 输出摆幅

![Swing](results/figures/swing.svg)

跟随器直流扫描 0.18–1.60 V 区间内保持 1 % 线性跟随，即 **1.42 Vpp**；相对 1.8 V 电源上下各留约 0.2 V
给 M6 / M7 的 Vdsat，保证两管仍在饱和区。

### 5.4 输入共模范围

![ICMR](results/figures/icmr.svg)

0.68–1.51 V 全范围内所有管子保持饱和（判据：Vns > 1.1·Vdsat5 且 Vn1 − Vns > 1.1·Vdsat1），
覆盖 0.9 V 标称共模点上下各约 0.6 V。

---

## 6. 一条命令复现

```bash
# 依赖：ngspice >= 36、Python >= 3.10、numpy / scipy / matplotlib
sudo apt-get install -y ngspice          # macOS: brew install ngspice
pip install -r requirements.txt

git clone https://github.com/lizhengyang-byte/amplifier-design-ai.git
cd amplifier-design-ai

python3 scripts/run_design.py --check    # 7 个测试台 + 出图 + 判定；不达标则退出码 1
```

| 产物 | 内容 |
| --- | --- |
| `results/metrics.json` | 全部指标 + 10 行 SPEC 判定 + 13 只管子工作点 |
| `results/device_table.md` | gm / gds / Id / Vdsat / gm-Id 表 |
| `results/figures/*.svg` | Bode、阶跃、摆幅、ICMR（同时输出 PNG 便于本地查看） |
| `results/raw/*.txt` | ngspice `.wrdata` 原始数据，任一数字可复算 |
| `results/netlists/*.sp` | 每次仿真实际使用的网表，可用 `ngspice -b` 单独打开 |

从解析初值重走一遍完整设计（而不是只验证最终尺寸）：

```bash
python3 scripts/design_sizing.py     # 解析式初值 → sizing_initial.json
python3 scripts/run_design.py        # 用初值仿真，看差距，再迭代尺寸
```

---

## 7. 文档体系

一个仓库里同时提供"给人读的"和"给机器复算的"两套材料：

| 文档 | 内容 | 位置 |
| --- | --- | --- |
| 产品介绍书（本文） | 定位、指标、架构、方法、结果、复现 | `README.md` |
| 规格书 | 10 项指标的来源、测量定义、测试台接法 | [`docs/spec.md`](docs/spec.md) |
| 设计报告 | 完整推导、迭代记录、每次改尺寸的动机与结果 | [`docs/design_report.md`](docs/design_report.md) |
| 完整版项目文档 | 上述文档合并为单一可分发文件（CI 自动生成） | [`docs/PROJECT_DOC.md`](docs/PROJECT_DOC.md) |
| 文档总览 | 各文档的分工与阅读顺序 | [`docs/README.md`](docs/README.md) |
| 配图脚本 | 本 README 中拓扑图与流程图的可重绘源码 | [`scripts/make_diagrams.py`](scripts/make_diagrams.py) |

同样的内容在飞书「放大器设计」文件夹里有一份在线阅读版（文档 + 波形图），便于评审与分享。

---

## 8. 关于模型卡（重要限制）

`models/cmos180.mod` 是**自建的 BSIM3v3.3 简化模型卡**（tox = 4 nm、|Vth0| = 0.4 V、
u0 = 600 / 150 cm²/Vs，含 DIBL、CLM 等短沟道效应），**不是代工厂 PDK**，绝对数值不可用于流片签核。

它存在的意义是：在没有 PDK 的环境里，也能把**完整流程**跑到"拓扑正确、二阶效应在位、指标可判定"的程度——
镜像极点、尾节点阻抗、体效应、CLM 都在模型里。

**换 PDK 即可复用全部流程**：替换 `models/cmos180.mod`，改 `scripts/amp_tb.py::SPEC`
（VDD 与 Vth 相关门限），再跑 `python3 scripts/run_design.py`。网表、指标提取、判定表、报告图会自动跟着变——
所有脚本里没有任何一处硬编码器件参数。

---

## 9. 仓库结构

```
amplifier-design-ai/
├── models/cmos180.mod          # BSIM3v3.3 180 nm 模型卡（自建，见 §8）
├── netlists/opamp_core.sp      # 由脚本生成的放大器子电路
├── scripts/
│   ├── amp_tb.py               # SPEC、初值、7 个测试台网表生成器
│   ├── design_sizing.py        # 解析式手算（gm/Id 法）
│   ├── simlib.py               # ngspice 调用与 wrdata 解析
│   ├── metrics.py              # 指标提取（AC / OP / TRAN / 摆幅 / ICMR）
│   ├── evaluate.py             # 串测试台 + SPEC 判定
│   ├── device_table.py         # 逐管工作点表
│   ├── make_plots.py           # 四张波形图
│   ├── make_diagrams.py        # 拓扑图与流程图（本文配图）
│   ├── build_doc.py            # 合并出 docs/PROJECT_DOC.md
│   └── run_design.py           # 一键入口
├── results/                    # 指标、波形、原始数据、netlist
├── docs/                       # 规格书、设计报告、配图、合并文档
├── sizing_final.json           # 最终尺寸（唯一来源）
└── .github/workflows/ci.yml    # push 自动重跑 + 判定 + 回写结果
```

---

## 10. 可复现性清单

| 层面 | 做法 |
| --- | --- |
| 尺寸 | 只有 `sizing_final.json`，网表全部生成 |
| 仿真 | 固定 ngspice 36 + `reltol=1e-4 abstol=1e-13`，保存每次实际网表 |
| 指标 | 全部从 `.wrdata` 重算，不手抄 |
| 判定 | `SPEC` 单一来源，`check_spec()` 自动出表，CI 用 `--check` 卡门限 |
| 环境 | `requirements.txt` 固定依赖，GitHub Actions 全流程复跑 |
| 配图 | 由 `scripts/make_diagrams.py` 生成，CI 同步更新，不依赖手工截图 |

---

## License

MIT，见 [`LICENSE`](LICENSE)。
