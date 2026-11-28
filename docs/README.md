# 项目文档（完整版）

本项目文档分四份，合起来覆盖从需求到验收的全部内容；飞书文件夹「放大器设计」里存有同内容的一套在线文档。

| # | 文档 | 内容 | 位置 |
| --- | --- | --- | --- |
| 1 | 项目说明 | 指标总览、一条命令复现、目录结构、模型卡限制 | [`README.md`](../README.md) |
| 2 | 规格书 | 10 项指标的门限、由来、测试台与测量定义 | [`spec.md`](spec.md) |
| 3 | 设计报告 | 拓扑、解析手算与仿真对账、尺寸表、补偿设计、九轮迭代记录、波形、局限 | [`design_report.md`](design_report.md) |
| 4 | 器件工作点表 | 13 个管子的 gm / gds / Id / Vdsat / gm-Id | [`../results/device_table.md`](../results/device_table.md) |

机器可读的指标汇总在 [`../results/metrics.json`](../results/metrics.json)（含 sizing、metrics、10 行 spec 判定与 devices），由 `python3 scripts/run_design.py` 生成。

## 建议阅读顺序

1. 先看 `README.md` 的指标表：知道这套设计做到了什么；
2. 再看 `spec.md`：知道门限为什么这么定（SR 与功耗、ICMR 与 Vth、GBW 与 PM 的相互约束）；
3. 然后读 `design_report.md`：拓扑选择、手算与仿真如何对账、九轮迭代中每个坑的根因；
4. 最后用 `device_table.md` 核对每只管子的工作点是否饱和。

## 一句话复现

```bash
git clone https://github.com/lizhengyang-byte/amplifier-design-ai
cd amplifier-design-ai && pip install -r requirements.txt
sudo apt-get install -y ngspice
python3 scripts/run_design.py --check   # 7 个测试台 + 4 张图 + 10 项判定，不达标退出码 1
```

产物落在 `results/`：`metrics.json`（指标）、`device_table.md`（工作点）、`figures/`（Bode/阶跃/摆幅/ICMR，png+svg）、`raw/`（wrdata 原始数据）、`netlists/`（本次实际网表）。

## 飞书套装

同一套文档在飞书文件夹「放大器设计」内：项目说明、规格书、设计报告、器件工作点表。

- 飞书文件夹：https://my.feishu.cn/drive/folder/PeX1fMwZIldL2IdwQAYcjmTin7e
- 主报告：https://my.feishu.cn/docx/Kk56dPs5toyx3KxP3g7cCWuxndg
