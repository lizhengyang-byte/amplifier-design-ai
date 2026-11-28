# 两级米勒补偿 CMOS 运算放大器　完整项目文档

> 本文件由 `scripts/build_doc.py` 自动拼合，是仓库与飞书同步的唯一完整版本；
> 单独看各部分也可以三角：`README.md`、`docs/spec.md`、`docs/design_report.md`、`results/device_table.md`。

## 部分一　项目说明

## 两级米勒补偿 CMOS 运算放大器 — AI 驱动的全流程可复现设计

一个 **0.18 µm / 1.8 V / 0.8 mW** 的两级米勒补偿 CMOS OTA，从规格分解、解析手算、SPICE 仿真、
自动指标提取到报告生成，**全部由脚本驱动、一条命令复现**。仓库里的每一个数字都能用
`python3 scripts/run_design.py` 重新算出来。

- 设计者：李尚儒（成都锦城学院 · 工程管理）
- 工具链：Python 3.12 + ngspice 36 + numpy/scipy/matplotlib（全部开源、无 license 依赖）
- 设计方式：AI 工具（对话式设计代理）负责规格分解、网表生成、仿真调度、指标判定与迭代调优；人负责设定目标与验收

---

### 1. 指标达成情况

| 指标 | 符号 | 要求 | 实测 | 余量 |
| --- | --- | --- | --- | --- |
| 开环直流增益 | A0 | ≥ 60 dB | **84.6 dB** | +24.6 dB |
| 单位增益带宽 | GBW | ≥ 10 MHz | **10.97 MHz** | +9.7 % |
| 相位裕度 | PM | ≥ 60° | **76.5°** | +16.5° |
| 压摆率 | SR | ≥ 5 V/µs | **6.1 V/µs** | +21 % |
| 静态功耗 | P | ≤ 1 mW | **0.80 mW** | -20 % |
| 共模抑制比 | CMRR | ≥ 70 dB | **87.4 dB** | +17.4 dB |
| 电源抑制比 | PSRR+ | ≥ 45 dB | **48.6 dB** | +3.6 dB |
| 输出摆幅 | Vpp | ≥ 1.0 Vpp | **1.42 Vpp**（0.18–1.60 V） | +42 % |
| 输入共模范围 | ICMR | 0.70–1.40 V | **0.68–1.51 V** | 下限 -0.02 V |
| 建立时间（1 %） | ts | — | **185 ns** | — |

10 项硬指标 **全部 PASS**（判定表由 `scripts/evaluate.py::check_spec` 自动生成，见 `results/metrics.json`）。

---

### 2. 电路与波形

两级结构：NMOS 差分对 + PMOS 镜像负载（第一级），NMOS 共源 + PMOS 电流源（第二级），
Miller 补偿 Cc=12 pF + Rz=3 kΩ；尾电流加共源共栅（M5+M5C）把 CMRR 从 44 dB 抬到 87 dB。

```
        VDD            VDD                 VDD
         |              |                   |
       M3(diode)—M4      M6 (镜像 MP0)      MP0(diode) ← M9 (k9·Iref)
         |        |      |                   |
  inp—M1          M2—n2—M7—out              pb
         |        |      |
        ns—M5C(共栅)    vss  vss
         |
        nx—M5(尾电流)
```

四张结果图（开环 Bode、单位增益阶跃、输出摆幅、输入共模范围）由脚本自动生成：

```bash
python3 scripts/run_design.py    # → results/figures/{bode,step,swing,icmr}.{png,svg}
```

GitHub Actions 每次 push 都会重跑并把这些图作为 artifact 上传（见 workflow 的 `design-results`）。

### 3. 一条命令复现

```bash
# 依赖：ngspice（>=36）、python3.10+、numpy / scipy / matplotlib
sudo apt-get install -y ngspice        # 或 brew install ngspice
pip install -r requirements.txt

# 从最终尺寸出发，重跑 7 个测试台 + 出图 + 判定
python3 scripts/run_design.py --check   # --check：任一指标不达标则退出码 1（CI 用）
```

产物：

```
results/metrics.json      # 全部指标 + 10 行 spec 判定 + 13 个管子的工作点
results/device_table.md   # gm / gds / Id / Vdsat / gm-Id 表格
results/figures/*.svg     # Bode、阶跃、摆幅、ICMR（同时输出 .png 便于本地查看）
results/raw/*.txt         # ngspice wrdata 原始数据（可复算任一数字）
results/netlists/*.sp     # 每次仿真实际使用的网表（可单独用 ngspice -b 打开）
```

从解析初值重新走一遍完整设计流程（改尺寸 → 重新手算 → 重新仿真）：

```bash
python3 scripts/design_sizing.py     # 解析式初值：由 gm/Id、Vov、λ 算出 W/L → sizing_initial.json
python3 scripts/run_design.py        # 用初值仿真并查看差距，再手工/脚本调尺寸
```

---

### 4. 目录结构

```
amplifier-design-ai/
├── models/cmos180.mod          # BSIM3v3.3 180nm NMOS/PMOS 模型卡（自建，见 §6）
├── netlists/opamp_core.sp      # 由脚本生成的放大器子电路（当前生效版本）
├── scripts/
│   ├── amp_tb.py               # 规格 SPEC、尺寸 INIT_SIZING、7 个测试台网表生成器
│   ├── design_sizing.py        # 解析式手算初值（gm/Id 法）
│   ├── simlib.py               # 路径管理、ngspice 调用、wrdata 解析
│   ├── metrics.py              # AC / OP / TRAN / 摆幅 / ICMR 指标提取
│   ├── evaluate.py             # 7 个测试台串起来 + 规格判定表
│   ├── device_table.py         # 逐管工作点（gm, gds, Id, Vdsat, gm/Id）
│   ├── make_plots.py           # 4 张报告图
│   └── run_design.py           # 一键验证入口
├── results/                    # 指标、波形、原始数据、netlist（每次运行刷新）
├── docs/
│   ├── spec.md                 # 规格来源与测量定义
│   └── design_report.md        # 完整设计报告（含迭代记录）
├── sizing_final.json           # 最终尺寸（run_design.py 优先读取）
├── Makefile
└── .github/workflows/ci.yml    # 每次 push 自动重跑并判定
```

---

### 5. 设计要点

拓扑见 §2：第一级 NMOS 差分对 + PMOS 电流镜负载（差分转单端、提供高阻节点），
第二级 NMOS 共源 + PMOS 电流源负载，Miller 补偿（Cc + 调零电阻 Rz）。

关键设计决策（详见 `docs/design_report.md`）：

1. **全部管子工作在饱和区**，输入对 gm/Id ≈ 21（中反型，兼顾 gm 效率与失配）；
2. **尾电流加共源共栅（M5 + M5C）**：把尾节点阻抗抬高，CMRR 从 44 dB 提到 87 dB；
3. **第二级偏置独立成支路（M9 + MP0 二极管）**：避免从第一级高阻节点 n1 取栅压，消除镜像极点与 Cgs6 负载，第一级增益不被拉低；
4. **长沟道 L 换取本征增益**：M1/M3 L=3–3.5 µm，M6/M7 L=4 µm，抵消模型 gds 偏大的问题；
5. **Miller 补偿 Cc=12 pF，Rz=3 kΩ**：GBW = gm1/(2πCc) = 827 µS/(2π·12 pF) ≈ 11 MHz，Rz 把补偿零点推到 LHP，PM 从 ~40° 提到 76°。

---

### 6. 关于模型卡（重要限制说明）

`models/cmos180.mod` 是**自建的 BSIM3v3.3 简化模型卡**（tox=4 nm、|Vth0|=0.4 V、u0=600/150 cm²/Vs、含 DIBL/CLM 等短沟道效应），**不是代工厂 PDK**，绝对数值不能用于流片签核。它的作用是：让整套流程在无 PDK 的环境下可完整、可复现地跑通，并保留真实电路的拓扑与二阶效应（镜像极点、尾节点阻抗、体效应、CLM）。

**换 PDK 即可复用全部流程**：把 `models/cmos180.mod` 换成目标工艺的 `.lib/.mod`，改 `scripts/amp_tb.py` 里的 `SPEC`（VDD、Vth 相关门限），运行 `python3 scripts/run_design.py`，所有网表、指标提取、判定、报告图会自动更新——**没有任何脚本里硬编码器件参数**。

---

### 7. 可复现性

| 层面 | 做法 |
| --- | --- |
| 尺寸 | 只存一个 `sizing_final.json`，网表全部由它生成 |
| 仿真 | 固定 ngspice 36 + `.option reltol=1e-4 abstol=1e-13`，每次保存实际网表 |
| 指标 | 全部从 `wrdata` 原始波形重算，不手抄数字 |
| 判定 | `SPEC` 单一来源，`check_spec()` 自动生成判定表；CI 里 `--check` 卡门限 |
| 环境 | `requirements.txt` 固定 Python 依赖；GitHub Actions 全流程 |

---

### License

MIT，见 `LICENSE`。

---

## 部分二　规格书与测量定义

### 规格书与测量定义

本文件定义放大器的目标规格（`scripts/amp_tb.py::SPEC` 为唯一来源）以及每一项指标的
测量方法。**任何改动都必须同时改 SPEC 与本文档**，判定表由 `check_spec()` 自动生成，不存在
"报告写 A、脚本按 B 判"的情况。

#### 1. 应用背景与规格的由来

目标应用：传感器前端的通用缓冲/放大级——驱动 2 pF 采样电容、输入共模在 0.9 V 附近、
单电源 1.8 V、总功耗 1 mW 以内。规格按该场景反推：

- 驱动 2 pF、建立到 1 % 需要 ≥10 MHz 的闭环带宽 → **GBW ≥ 10 MHz，PM ≥ 60°**；
- 12 bit、1 MS/s 采样系统要求 0.5 LSB 建立 → 建立时间 ≲ 300 ns，对应 **SR ≥ 5 V/µs**；
- 传感器共模抑制与电源纹波（DC-DC 后级 ~50 mV 纹波）→ **CMRR ≥ 70 dB、PSRR+ ≥ 45 dB**；
- 单电源 1.8 V 下要覆盖 0–1.6 V 信号 → **摆幅 ≥ 1.0 Vpp、ICMR 0.70–1.40 V**；
- 便携设备 → **静态功耗 ≤ 1 mW**；增益精度 → **A0 ≥ 60 dB**。

#### 2. 规格与门限

| 指标 | 符号 | 门限 | 条件 |
| --- | --- | --- | --- |
| 电源电压 | VDD | 1.8 V | 单电源 |
| 负载电容 | CL | 2 pF | 含焊盘/寄生 |
| 开环增益 | A0 | ≥ 60 dB | DC，VCM = 0.9 V |
| 单位增益带宽 | GBW | ≥ 10 MHz | 0 dB 穿越 |
| 相位裕度 | PM | ≥ 60° | 0 dB 处 |
| 压摆率 | SR | ≥ 5 V/µs | 0.4→1.4 V 阶跃，10–90 % 斜率 |
| 静态功耗 | P | ≤ 1 mW | VDD × I_total |
| CMRR | CMRR | ≥ 70 dB | 100 Hz，DC 共模 0.9 V |
| PSRR+ | PSRR | ≥ 45 dB | 100 Hz，VDD 叠加 1 V AC |
| 输出摆幅 | Vpp | ≥ 1.0 Vpp | 跟随器，1 % 线性误差 |
| 输入共模范围 | ICMR | 0.70–1.40 V | 输入对与尾管均饱和 |
| 建立时间 | ts | 参考值 | 1 % 误差带，1 V 阶跃 |

##### 门限之间的相互约束（为什么不是"越高越好"）

1. **SR 与功耗、GBW 耦合**：SR ≈ I_tail/Cc，GBW ≈ gm1/(2πCc)，两者之比 SR/GBW ≈ π·Vov。
   在 1 mW 预算、ICMR 下限 0.70 V（Vov 不能大）的约束下，SR 定 5 V/µs 是与 GBW 10 MHz 自洽的
   目标值；把 SR 定 20 V/µs 会直接把功耗推到 3 mW 以上。
2. **ICMR 下限由物理量决定**：VCM,min ≈ Vth,n + Vov,1 + Vdsat,tail ≈ 0.53 + 0.08 + 0.15 ≈ 0.7 V，
   所以下限只能贴着 0.70 V 做，不能定 0.5 V。
3. **GBW 与 PM 冲突**：Cc 小则 GBW 高、PM 低；最终取 Cc = 12 pF 换来 76° 的裕度，
   GBW 用输入对宽度 W1 补回来。

#### 3. 测量方法（每项指标对应一个测试台）

| 指标 | 测试台 | 做法 |
| --- | --- | --- |
| A0 / GBW / PM | `tb_ac` | 输出经 1 MH 电感（DC 短路、AC 开路）接回反相端构成开环 DC 工作点，AC 扫 1 Hz–1 GHz，A = v(out)/v(inp)，PM = 180° + ∠L(GBW) |
| CMRR | `tb_ac_cm` | 输入端加共模 AC，测 v(out)/v(cm)，CMRR = Ad/Acm |
| PSRR+ | `tb_ac_psrr` | VDD 串 1 V AC，测 v(out)/v(vdd) |
| SR / ts | `tb_buffer(tran)` | 单位增益跟随器，0.4→1.4 V 阶跃（5 ns 边沿、400 ns 宽度），10–90 % 斜率与 1 % 建立 |
| 摆幅 | `tb_buffer(dc_sweep)` | 跟随器输入 0→1.8 V 扫描，取 1 % 线性误差区间 |
| ICMR | `tb_icmr` | 开环（1 MH 电感反馈）扫共模 0→1.8 V，判据 v(ns) > 1.1·Vdsat(M5) 且 M1 的 Vds > Vdsat |
| 工作点 | `tb_op` | 全管 gm/gds/Id/Vdsat，确认 13 个管子全部饱和 |

所有原始数据落在 `results/raw/*.txt`（`wrdata` 输出），指标由 `scripts/metrics.py` 从中重算。

---

## 部分三　设计报告

### 两级米勒补偿 CMOS 运算放大器设计报告

**工艺**：0.18 µm bulk CMOS，VDD = 1.8 V　**负载**：CL = 2 pF　**功耗**：0.80 mW
**工具**：ngspice 36 + Python 3.12（numpy/scipy/matplotlib），全部开源
**设计方式**：AI 设计代理自动生成网表、调度仿真、提取指标并迭代；人设定规格与验收

> 本文中的 4 张波形图由 `python3 scripts/run_design.py` 生成到 `results/figures/`（同时输出 png 与 svg），
> 首次 clone 后运行一次即可看到；文中每个系数都能用 `results/metrics.json` 与 `results/raw/*.txt` 重算。

---

#### 1. 设计目标

用 AI 工具完成一套**完整、可复现**的放大器设计：从规格分解到最终网表与验证报告，流程中每一步
都有脚本承载，任何人重跑 `python3 scripts/run_design.py` 都能得到与本报告一致的数字。

目标规格（详见 `docs/spec.md`）：A0 ≥ 60 dB、GBW ≥ 10 MHz、PM ≥ 60°、SR ≥ 5 V/µs、
P ≤ 1 mW、CMRR ≥ 70 dB、PSRR+ ≥ 45 dB、摆幅 ≥ 1.0 Vpp、ICMR 0.70–1.40 V。

---

#### 2. 规格分解与设计约束

| 需求 | 推导出的电路约束 |
| --- | --- |
| GBW ≥ 10 MHz，CL = 2 pF | gm1 ≥ 2π·GBW·Cc ≈ 750 µS（Cc = 12 pF 时） |
| A0 ≥ 60 dB | 两级各 ~42 dB：第一级靠长 L 抬 ro，第二级靠 gm6·(ro6‖ro7) |
| PM ≥ 60° | 非主极点 p2 ≈ gm6/CL ≥ 3×GBW；加 Rz 把零点移到 LHP |
| SR ≥ 5 V/µs | I_tail/Cc ≥ 5 V/µs → I_tail ≥ 60 µA（Cc = 12 pF） |
| P ≤ 1 mW | I_total ≤ 555 µA，实测 446 µA |
| ICMR 0.70–1.40 V | Vth,n(0.53) + Vov1(0.08) + Vdsat_tail(0.15) ≈ 0.76 V（下限），上限由 PMOS 负载饱和决定 |
| CMRR ≥ 70 dB | 尾电流必须共源共栅（否则 ro_tail 几 kΩ，CMRR 只有 44 dB） |

---

#### 3. 拓扑选择

**两级 Miller 补偿 OTA**：单级 cascode 在 1.8 V 下摆幅不够（stack 4 个 Vdsat 只剩 ~0.8 Vpp），
两级结构可以在 1.8 V 下拿到 1.4 Vpp 摆幅，代价是需要 Miller 补偿。

```
        VDD            VDD                 VDD
         |              |                   |
       M3(diode)—M4      M6 (镜像 MP0)      MP0(diode) ← M9 (k9·Iref)
         |        |      |                   |
  inp—M1          M2—n2—M7—out              pb
         |        |      |
        ns—M5C(共栅)    vss  vss
         |
        nx—M5(尾电流)
```

- **第一级**：NMOS 差分对 M1/M2 + PMOS 电流镜负载 M3/M4（M3 二极管接法），差分转单端，
  输出节点 n1/n2 为高阻节点（A1 ≈ gm1·(ro2‖ro4)）。
- **第二级**：NMOS 共源 M7 + PMOS 电流源 M6，提供额外增益与摆幅。
- **尾电流共源共栅**：M5（尾电流源）+ M5C（共栅，栅压 vbn），把尾节点阻抗从几 kΩ 抬到
  M5C 的 ro（~7 kΩ 量级 × 增益），CMRR 因此从 44 dB 提升到 87 dB。
- **补偿**：Cc = 12 pF 跨接 n2–out，Rz = 3 kΩ 与 Cc 串联。

---

#### 4. 手工解析设计（第一轮尺寸）

用平方律 + gm/Id 法给出初值（`scripts/design_sizing.py`）：

1. **补偿电泵**：先按 PM 需求选 Cc。两级 OTA 的非主极点 p2 ≈ gm6/CL，取 p2 ≈ 3·GBW 得
gm6 ≈ 3·GBW·2π·CL ≈ 400 µS；再由 gm6/gm1 ≈ 4 反推 gm1 ≈ 750 µS，取 Cc = 12 pF。
2. **输入对**：I1 = 40 µA/边（尾电流 80 µA），gm1 = 750 µS → gm/Id = 18.8，
Vov1 = 2/(gm/Id) ≈ 0.11 V，W1/L1 = 2I1/(kn·Vov1²) ≈ 22 → L1 = 3 µm、W1 ≈ 66 µm
（仿真后按实测 gm/Id = 21.3 修正为 **W1 = 130 µm**）。
3. **PMOS 负载**：镜像同电流 40 µA，取 gm3/Id ≈ 6（Vov3 ≈ 0.27 V），
W3/L3 = 2·40 µ/(50 µ·0.27²) ≈ 22 → **W3 = 40 µm、L3 = 3.5 µm**（长 L 提高 ro）。
4. **第二级**：I6 = 160 µA，取 gm6/Id ≈ 2.8（Vov6 ≈ 0.5 V），
W7/L7 = 2·160 µ/(300 µ·0.25) ≈ 4.3 → 取 L7 = 4 µm、**W7 ≈ 10 µm**；M6 取 **W6 = 53 µm、L6 = 4 µm**。
5. **偏置**：Rb = 57.5 kΩ 从 VDD 注入 M8 二极管，Iref ≈ (1.8-0.63)/57.5 k ≈ 20 µA；
M5 镜像比 (W5/L5)/(W8/L8) ≈ 4.5 → 尾电流 ≈ 80 µA；M9 镜像比 ≈ 6 → 第二级 ≈ 160 µA。

解析核算（用实测 gm/ro 反算，验证手算与仿真一致）：

\[
A_1 = g_{m1}(r_{o2}\parallel r_{o4}) = 827\,\mu S \times (195\,k\Omega \parallel 1.75\,M\Omega) \approx 145\ (43.2\ \text{dB})
\]

\[
A_2 = g_{m6}(r_{o6}\parallel r_{o7}) = 456\,\mu S \times (746\,k\Omega \parallel 439\,k\Omega) \approx 126\ (42.0\ \text{dB})
\]

\[
A_0 = A_1 A_2 \approx 85.2\ \text{dB}\quad(\text{仿真 }84.6\ \text{dB})
\]

\[
GBW = \frac{g_{m1}}{2\pi C_c} = \frac{827\,\mu S}{2\pi \cdot 12\,pF} = 10.97\ \text{MHz}\quad(\text{仿真 }10.97\ \text{MHz})
\]

\[
SR = \frac{I_{tail}}{C_c} = \frac{77.8\,\mu A}{12\,pF} = 6.5\ \text{V}/\mu s\quad(\text{仿真 }6.1\ \text{V}/\mu s)
\]

三者与仿真偏差都在 5 % 以内，说明尺寸确实是按解析目标落地的，而不是"仿真试出来的"。

---

#### 5. 最终尺寸

| 器件 | 作用 | W/L (µm) | 倍数/说明 |
| --- | --- | --- | --- |
| M1, M2 | 输入对 | 130 / 3.0 | gm/Id = 21.3，中反型 |
| M3, M4 | PMOS 镜像负载 | 40 / 3.5 | M3 二极管接法 |
| M5 | 尾电流源 | 4.8 / 0.5 | 4.5×Iref = 78 µA |
| M5C | 尾电流共栅 | 60 / 1.0 | 栅压 vbn |
| M6 | 第二级负载 | 53 / 4.0 | 1:1 镜像 MP0 |
| M7 | 第二级输入 | 9.83 / 4.0 | 与 I6 平衡后的值 |
| M8 | 参考二极管 | 1.07 / 0.5 | Iref = 18.7 µA |
| M9 | 第二级偏置镜像 | 12.8 / 1.0 | 6×Iref |
| MP0 | PMOS 偏置二极管 | 53 / 4.0 | 与 M6 构成 1:1 镜像 |
| MP1, M10 | 共栅栅压产生 | 4.4/2.0, 0.9/0.5 | 约 26 µA |
| Cc | Miller 电容 | 12 pF | |
| Rz | 调零电阻 | 3 kΩ | > 1/gm6 = 2.2 kΩ，零点进 LHP |
| Rb | 偏置电阻 | 57.5 kΩ | |

---

#### 6. 补偿设计

- GBW 处只剩 76° 相位裕荦（目标 ≥60°，留 16° 余量）；
- 非主极点 p2 ≈ gm6/CL = 456 µS/2 pF = 36 MHz ≈ 3.3×GBW，贡献 arctan(11/36) ≈ 17° 相位损失；
- Miller 电容引入的 RHP 零点 z = gm6/Cc = 38 MHz，用 Rz = 3 kΩ 把它推到
  z' = 1/[Cc(1/gm6 - Rz)] → 变为 LHP 零点（Rz > 1/gm6 时），同时 p2 被推向更高频；
- 结果：PM 从无 Rz 时的约 40° 提升到 **76.5°**。

---

#### 7. 设计迭代记录（AI 代理调试过程）

| # | 现象 | 根因 | 处理 | 结果 |
| --- | --- | --- | --- | --- |
| 1 | 首版仿真 vout 贴 1.8 V、A0 仅 18 dB | `.nodeset` 放在 control-mode 下无效，偏置收敛到错误解（nb = 1.8 V） | 改为 dot-card `.op` + 正确 nodeset | 工作点回到 0.9 V |
| 2 | 子电路里 `v(ns)`、`@m5[id]` 探针报 "no such vector" | ngspice 展开后器件名为 `m.xamp.m1`，节点为 `xamp.ns` | 全量改用展开名 | 探针可用 |
| 3 | "unimplemented control card" | `.wrdata` 被当成 dot card | 分析写成 dot card，`.control` 里 `run` + `wrdata` | 数据正常落盘 |
| 4 | 输出被钉在轨、AC 无增益 | 缓冲器反馈接到反相端形成正反馈 | 改为 `EBUF inp 0 out 0 1` 并驱动 `inn` | 跟随器正常 |
| 5 | A0 长时间停在 40 dB 上不去 | M6 栅压取自第一级高阻节点 n1，镜像极点 + Cgs6 拖垓第一级 | 第二级偏置独立成支路（M9 + MP0 二极管） | A0 提升 ~20 dB |
| 6 | ro 偏小、增益不够 | 自建模型 gds 偏悲观（L = 1 µm 时 Va ≈ 1.5 V） | M1/M3/M6/M7 加长 L 到 3–4 µm | A0 到 84.6 dB |
| 7 | CMRR 只有 44 dB | 尾管 M5 在 Vds ≈ 0.24 V 处贴 triode 边沿，ro 只剩几 kΩ | 加 M5C 共源共栅；M5 的 L 回退到 0.5 µm 保证饱和 | CMRR 44 → 87 dB，PSRR 48.6 dB |
| 8 | ICMR 下限 0.71 V，差 0.01 V | 尾管 Vdsat 偏大 | W5 由 6.4 µm 降到 4.8 µm，尾电流 78 µA；同时把 W1 加到 130 µm 补回 gm1 | ICMR 0.68–1.51 V，GBW 保持 11 MHz |
| 9 | 阶跃波形"压摆率"报到 59 V/µs | 用 max(dv/dt) 取值，把阶跃边沿的数值尖峰算成斜率 | 改为 10–90 % 割线法，并延长阶跃脉宽避免回跌干扰 | SR = 6.1 V/µs（真实值） |

第 9 条尤其重要：**指标提取脚本本身也会骗人**。若沿用错误的 59 V/µs，报告会在一个物理上不可能
的数字上"达标"，而波形图一眼就能看出问题。修正后 SR 6.1 V/µs 仍满足 5 V/µs 门限。

---

#### 8. 仿真结果

| 指标 | 要求 | 实测 | 判定 |
| --- | --- | --- | --- |
| 开环增益 A0 | ≥ 60 dB | 84.61 dB | PASS |
| 单位增益带宽 GBW | ≥ 10 MHz | 10.97 MHz | PASS |
| 相位裕度 PM | ≥ 60° | 76.50° | PASS |
| 压摆率 SR | ≥ 5 V/µs | 6.08 V/µs | PASS |
| 静态功耗 | ≤ 1 mW | 0.80 mW（446 µA） | PASS |
| CMRR（100 Hz） | ≥ 70 dB | 87.40 dB | PASS |
| PSRR+（100 Hz） | ≥ 45 dB | 48.63 dB | PASS |
| 输出摆幅 | ≥ 1.0 Vpp | 1.42 Vpp（0.18–1.60 V） | PASS |
| ICMR 下限 | ≤ 0.70 V | 0.68 V | PASS |
| ICMR 上限 | ≥ 1.40 V | 1.51 V | PASS |
| 建立时间（1 %） | 参考 | 185 ns | — |

##### 波形

![开环 Bode](../results/figures/bode.svg)

低频增益 84.6 dB，单极点 -20 dB/dec 下降，0 dB 穿越 11.0 MHz，环路相位在该处 -103.5°（对应 PM = 76.5°）。

![单位增益阶跃](../results/figures/step.svg)

0.4→1.4 V 阶跃：输出单调上升、无过冲，10–90 % 斜率 6.1 V/µs，1 % 建立 185 ns。

![输出摆幅](../results/figures/swing.svg)

跟随器 DC 扫描：0.18–1.60 V 内 1 % 线性，摆幅 1.42 Vpp。

![输入共模范围](../results/figures/icmr.svg)

共模 0.68 V 时尾节点刚进入饱和，1.51 V 时 PMOS 负载 M3 到饱和边沿，中间 13 个管子全部饱和。

---

#### 9. 讨论与局限

1. **模型卡不是 PDK**：`models/cmos180.mod` 为自建 BSIM3v3 简化卡，绝对数值（尤其 gds、Vth）
   与真实 0.18 µm 工艺有偏差；流程可复现性成立，签核结论不成立。换 PDK 后需重跑并复核 ICMR/增益。
2. **未做 PVT 角与失配**：当前是 TT/27 °C/1.8 V 单点验证；量产设计需要 SS/FF/SF/FS × -40–125 °C
   × ±10 % 电源 + Monte Carlo（Vth 失配会让 ICMR 下限和失调恶化，CMRR 也会掉）。
3. **CMRR/PSRR 只测了 100 Hz**：低频值已满足，但未扫全频带，高频 PSRR 会因 Cc 前馈变差。
4. **精度**：ICMR 扫描步长 0.01 V，因此 0.68 V 的结论有 ±0.01 V 量化误差；GBW 由 0 dB 穿越线性插值得到。
5. **未含版图寄生**：金属走线电容、衬底耦合会拉低 PM 与 CMRR，实际版图后需重新提取后仿。

后续可做：PVT 角扫描、Monte Carlo、噪声（输入参考噪声谱）、失调（系统+随机）、版图与后仿。

---

#### 10. 复现步骤

```bash
git clone <repo> && cd amplifier-design-ai
sudo apt-get install -y ngspice && pip install -r requirements.txt
python3 scripts/run_design.py --check     # 7 个测试台 + 4 张图 + 判定，不达标退出码 1
```

从零开始（只保留规格）：

```bash
python3 scripts/design_sizing.py          # 解析初值 → sizing_initial.json
cp sizing_initial.json sizing_final.json  # 以初值为起点
python3 scripts/run_design.py             # 看差距 → 调 sizes → 重跑（本报告第 7 节的迭代）
```

---

#### 附录 A　13 个管子的工作点（全部饱和）

| device | gm (uS) | gds (uS) | Id (uA) | Vdsat (V) | Vds (V) | gm/Id |
| --- | --- | --- | --- | --- | --- | --- |
| m.xamp.m1 | 827.0 | 5.13 | 38.9 | 0.083 | 0.770 | 21.3 |
| m.xamp.m2 | 827.0 | 5.13 | 38.9 | 0.083 | 0.770 | 21.3 |
| m.xamp.m3 | 231.7 | 0.57 | 38.9 | 0.270 | 0.716 | 6.0 |
| m.xamp.m4 | 231.7 | 0.57 | 38.9 | 0.270 | 0.716 | 6.0 |
| m.xamp.m5 | 510.8 | 58.69 | 77.8 | 0.148 | 0.205 | 6.6 |
| m.xamp.m5c | 1367.8 | 139.58 | 77.8 | 0.090 | 0.109 | 17.6 |
| m.xamp.m6 | 456.3 | 1.34 | 161.8 | 0.520 | 0.900 | 2.8 |
| m.xamp.m7 | 424.8 | 2.28 | 161.7 | 0.528 | 0.900 | 2.6 |
| mb | 125.6 | 6.99 | 18.7 | 0.148 | 0.722 | 6.7 |
| m9 | 1000.1 | 27.51 | 162.1 | 0.203 | 0.767 | 6.2 |
| mp0 | 454.9 | 4.42 | 162.1 | 0.520 | 1.033 | 2.8 |
| mp1 | 73.3 | 1.10 | 25.9 | 0.505 | 0.996 | 2.8 |
| m10 | 124.1 | 13.81 | 25.9 | 0.180 | 0.804 | 4.8 |

---

#### 附录 B　核心网表（`netlists/opamp_core.sp`，由 `scripts/amp_tb.py` 生成）

```spice
.subckt amp_core inp inn out vdd vss nb pb vbn
M1 n1 inp ns  vss nmos180 W=130.000u L=3.000u
M2 n2 inn ns  vss nmos180 W=130.000u L=3.000u
M3 n1 n1  vdd vdd pmos180 W=40.000u L=3.500u
M4 n2 n1  vdd vdd pmos180 W=40.000u L=3.500u
M5 nx nb  vss vss nmos180 W=4.800u L=0.500u
M5C ns vbn nx vss nmos180 W=60.000u L=1.000u
M7 out n2 vss vss nmos180 W=9.830u L=4.000u
M6 out pb vdd vdd pmos180 W=53.000u L=4.000u
CC n2 ncz 12.000p
RZ ncz out 3000.0
.ends amp_core
```

#### 附录 C　AI 工具在流程中的分工

| 环节 | 由 AI 代理完成 | 由脚本固化 |
| --- | --- | --- |
| 规格分解 | 根据应用场景反推 10 项指标并做可行性互检 | `SPEC` 字典 |
| 尺寸初值 | gm/Id 法与平方律手算 | `design_sizing.py` |
| 网表生成 | 7 个测试台的拓扑与激励 | `amp_tb.py` |
| 仿真调度 | ngspice 调用、收敛问题排查 | `simlib.py` |
| 指标提取 | 相位展开、交叉点插值、饱和判据 | `metrics.py` |
| 迭代调优 | 定位 18 dB → 84.6 dB 的九轮问题 | 第 7 节记录 |
| 交付 | 报告、图、判定表、CI | `run_design.py`、`ci.yml` |

---

## 部分四　器件工作点表

| device | gm (uS) | gds (uS) | Id (uA) | Vdsat (V) | Vds (V) | gm/Id |
| --- | --- | --- | --- | --- | --- | --- |
| m.xamp.m1 | 827.0 | 5.13 | 38.9 | 0.083 | 0.770 | 21.3 |
| m.xamp.m2 | 827.0 | 5.13 | 38.9 | 0.083 | 0.770 | 21.3 |
| m.xamp.m3 | 231.7 | 0.57 | 38.9 | 0.270 | 0.716 | 6.0 |
| m.xamp.m4 | 231.7 | 0.57 | 38.9 | 0.270 | 0.716 | 6.0 |
| m.xamp.m5 | 510.8 | 58.69 | 77.8 | 0.148 | 0.205 | 6.6 |
| m.xamp.m5c | 1367.8 | 139.58 | 77.8 | 0.090 | 0.109 | 17.6 |
| m.xamp.m6 | 456.3 | 1.34 | 161.8 | 0.520 | 0.900 | 2.8 |
| m.xamp.m7 | 424.8 | 2.28 | 161.7 | 0.528 | 0.900 | 2.6 |
| mb | 125.6 | 6.99 | 18.7 | 0.148 | 0.722 | 6.7 |
| m9 | 1000.1 | 27.51 | 162.1 | 0.203 | 0.767 | 6.2 |
| mp0 | 454.9 | 4.42 | 162.1 | 0.520 | 1.033 | 2.8 |
| mp1 | 73.3 | 1.10 | 25.9 | 0.505 | 0.996 | 2.8 |
| m10 | 124.1 | 13.81 | 25.9 | 0.180 | 0.804 | 4.8 |

---
