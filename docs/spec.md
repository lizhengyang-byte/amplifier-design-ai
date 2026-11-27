# 规格书与测量定义

本文件定义放大器的目标规格（`scripts/amp_tb.py::SPEC` 为唯一来源）以及每一项指标的
测量方法。**任何改动都必须同时改 SPEC 与本文档**，判定表由 `check_spec()` 自动生成，不存在
"报告写 A、脚本按 B 判"的情况。

## 1. 应用背景与规格的由来

目标应用：传感器前端的通用缓冲/放大级——驱动 2 pF 采样电容、输入共模在 0.9 V 附近、
单电源 1.8 V、总功耗 1 mW 以内。规格按该场景反推：

- 驱动 2 pF、建立到 1 % 需要 ≥10 MHz 的闭环带宽 → **GBW ≥ 10 MHz，PM ≥ 60°**；
- 12 bit、1 MS/s 采样系统要求 0.5 LSB 建立 → 建立时间 ≲ 300 ns，对应 **SR ≥ 5 V/µs**；
- 传感器共模抑制与电源纹波（DC-DC 后级 ~50 mV 纹波）→ **CMRR ≥ 70 dB、PSRR+ ≥ 45 dB**；
- 单电源 1.8 V 下要覆盖 0–1.6 V 信号 → **摆幅 ≥ 1.0 Vpp、ICMR 0.70–1.40 V**；
- 便携设备 → **静态功耗 ≤ 1 mW**；增益精度 → **A0 ≥ 60 dB**。

## 2. 规格与门限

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

### 门限之间的相互约束（为什么不是"越高越好"）

1. **SR 与功耗、GBW 耦合**：SR ≈ I_tail/Cc，GBW ≈ gm1/(2πCc)，两者之比 SR/GBW ≈ π·Vov。
   在 1 mW 预算、ICMR 下限 0.70 V（Vov 不能大）的约束下，SR 定 5 V/µs 是与 GBW 10 MHz 自洽的
   目标值；把 SR 定 20 V/µs 会直接把功耗推到 3 mW 以上。
2. **ICMR 下限由物理量决定**：VCM,min ≈ Vth,n + Vov,1 + Vdsat,tail ≈ 0.53 + 0.08 + 0.15 ≈ 0.7 V，
   所以下限只能贴着 0.70 V 做，不能定 0.5 V。
3. **GBW 与 PM 冲突**：Cc 小则 GBW 高、PM 低；最终取 Cc = 12 pF 换来 76° 的裕度，
   GBW 用输入对宽度 W1 补回来。

## 3. 测量方法（每项指标对应一个测试台）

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
