# 两级米勒补偿 CMOS 运算放大器 — AI 驱动的全流程可复现设计

一个 **0.18 µm / 1.8 V / 0.8 mW** 的两级米勒补偿 CMOS OTA，从规格分解、解析手算、SPICE 仿真、
自动指标提取到报告生成，**全部由脚本驱动、一条命令复现**。仓库里的每一个数字都能用
`python3 scripts/run_design.py` 重新算出来。

- 设计者：李尚儒（成都锦城学院 · 工程管理）
- 工具链：Python 3.12 + ngspice 36 + numpy/scipy/matplotlib（全部开源、无 license 依赖）
- 设计方式：AI 工具（对话式设计代理）负责规格分解、网表生成、仿真调度、指标判定与迭代调优；人负责设定目标与验收

---

## 1. 指标达成情况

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

## 2. 电路与波形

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

## 3. 一条命令复现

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

## 4. 目录结构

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

## 5. 设计要点

拓扑见 §2：第一级 NMOS 差分对 + PMOS 电流镜负载（差分转单端、提供高阻节点），
第二级 NMOS 共源 + PMOS 电流源负载，Miller 补偿（Cc + 调零电阻 Rz）。

关键设计决策（详见 `docs/design_report.md`）：

1. **全部管子工作在饱和区**，输入对 gm/Id ≈ 21（中反型，兼顾 gm 效率与失配）；
2. **尾电流加共源共栅（M5 + M5C）**：把尾节点阻抗抬高，CMRR 从 44 dB 提到 87 dB；
3. **第二级偏置独立成支路（M9 + MP0 二极管）**：避免从第一级高阻节点 n1 取栅压，消除镜像极点与 Cgs6 负载，第一级增益不被拉低；
4. **长沟道 L 换取本征增益**：M1/M3 L=3–3.5 µm，M6/M7 L=4 µm，抵消模型 gds 偏大的问题；
5. **Miller 补偿 Cc=12 pF，Rz=3 kΩ**：GBW = gm1/(2πCc) = 827 µS/(2π·12 pF) ≈ 11 MHz，Rz 把补偿零点推到 LHP，PM 从 ~40° 提到 76°。

---

## 6. 关于模型卡（重要限制说明）

`models/cmos180.mod` 是**自建的 BSIM3v3.3 简化模型卡**（tox=4 nm、|Vth0|=0.4 V、u0=600/150 cm²/Vs、含 DIBL/CLM 等短沟道效应），**不是代工厂 PDK**，绝对数值不能用于流片签核。它的作用是：让整套流程在无 PDK 的环境下可完整、可复现地跑通，并保留真实电路的拓扑与二阶效应（镜像极点、尾节点阻抗、体效应、CLM）。

**换 PDK 即可复用全部流程**：把 `models/cmos180.mod` 换成目标工艺的 `.lib/.mod`，改 `scripts/amp_tb.py` 里的 `SPEC`（VDD、Vth 相关门限），运行 `python3 scripts/run_design.py`，所有网表、指标提取、判定、报告图会自动更新——**没有任何脚本里硬编码器件参数**。

---

## 7. 可复现性

| 层面 | 做法 |
| --- | --- |
| 尺寸 | 只存一个 `sizing_final.json`，网表全部由它生成 |
| 仿真 | 固定 ngspice 36 + `.option reltol=1e-4 abstol=1e-13`，每次保存实际网表 |
| 指标 | 全部从 `wrdata` 原始波形重算，不手抄数字 |
| 判定 | `SPEC` 单一来源，`check_spec()` 自动生成判定表；CI 里 `--check` 卡门限 |
| 环境 | `requirements.txt` 固定 Python 依赖；GitHub Actions 全流程 |

---

## License

MIT，见 `LICENSE`。
