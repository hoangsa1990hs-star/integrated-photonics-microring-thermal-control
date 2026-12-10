# 运行说明与指标定义

## 推荐入口：隔离运行

建议使用 Python 3.11 虚拟环境安装固定依赖。

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/check_repository.py
python tools/reproduce.py --mode smoke
python tools/reproduce.py --mode full
```

可以添加 `--output build/my-run`，目标目录必须尚不存在。所有模式默认写入新建的 `build/` 子目录，并检查发布数据、图形的哈希不变。

| 模式 | 实际执行 | 输出 |
|---|---|---|
| smoke | 物理不变量、SciPy 优化器对照、标称回归、边界测试 | tests.log、reproduction.json |
| full | 单环 200 组、双环 100 组四控制器、全部数值文件比较、独立公式审计及九组绘图 | data/、figures/、figure_data/、审计结果及日志 |
| figures | 从发布数据重绘九组图 | figures/、figure_data/、plot.log |

完整模式通常需要几十秒至数分钟，实际耗时取决于机器。失败会返回非零退出码并尽可能记录原因。输出目录已存在时应更换名称；不传 `--output` 则自动生成新名称。

完整模式先比较新结果与发布基线，再用审计参数 `--skip-rerun` 省去重复计算；复振幅传输、热状态方程和指标检查仍全部执行。浮点比较采用 `rtol=1e-7`、`atol=1e-8`，同时记录字节是否一致。`environment.json` 记录实际平台，不要求与原机器逐字相同。

## 兼容的脚本入口

```bash
python simulate.py
python innovation.py
python plot_paper.py
```

旧入口会覆盖根目录对应的 data/ 和 figures/。复核论文结果优先使用隔离入口。历史审计程序仍可独立运行；prepare_audit.py 会更新其所在目录的 original_hashes.json。

## 常见问题

- Windows 找不到 python：使用 py -3.11；已激活虚拟环境时使用 python。
- 缺少中文字体：快速测试不受影响。完整绘图需要 Microsoft YaHei、Noto Sans CJK（优先 SC，兼容 JP/TC 字体面）、Noto Sans SC 或 SimHei；Ubuntu 可安装 fonts-noto-cjk。
- 文件清单不匹配：先检查 git diff，确认改动来源，不要直接刷新清单掩盖未知变化。
- 回归比较失败：检查参数、种子、单位、采样周期和依赖，查看输出目录的日志；不要把所有差异直接归因于浮点误差。

## 环境和参数

已核查环境为 Python 3.11.9、NumPy 2.2.6、SciPy 1.16.3 和 Matplotlib 3.10.8。核心参数保存在 `data/parameters.json`，程序常量区与函数参数是修改入口。

- 单环 `B_GHZ` 为带宽，`S_NM_K` 为热灵敏度，`ETA` 为加热效率，`TAU` 为热时间常数，`P_MAX` 为功率上限；`KP/KI/DT` 为控制增益和采样周期。
- 双环 `run()` 接收真实及估计热矩阵、时间常数、灵敏度、带宽、噪声和延迟；`delay` 的单位为采样步，乘以 `TS` 才是秒。
- 科学模型和数据保留论文计算时的实现；调整参数后需要同步更新论文中的数值和图表。

## 随机种子

| 用途 | 种子 |
|---|---|
| 单环标称观测 | 20261208 |
| 单环 200 组参数抽样 | 20261209 |
| 单环第 j 组观测 | 20261208 + 100 + j，j 从 0 起 |
| 双环标定 / 标称观测 | 20261280 / 20261290 |
| 双环 100 组参数抽样 | 20261301 |
| 双环第 i 组四种控制器观测 | 同为 20261400 + i，i 从 0 起 |
| 附加 30 组标定 / 观测 | 20270000 + i / 20271000 + i |

## 文件、单位及比较

`data/metrics.json` 和 `data/innovation_metrics.json` 是单环和双环的指标汇总。`data/cascade_paired_100.csv` 包含 100 组参数、四种控制器共 400 行指标；配对样本原始时序可按相同参数和种子重新生成。

列名后缀 `_s`、`_nm`、`_pm`、`_mW`、`_dB` 分别表示秒、纳米、皮米、毫瓦和分贝。`excess_loss_dB` 是相对对准峰值的附加损耗，不包括固定插入损耗。`late_*` 在单环中对应 8–12 ms、在双环中对应 6–8 ms；双环均方根对两个环和该时段样本共同取平均。

`independent`、`boosted`、`decoupled`、`constrained` 分别是独立 PI、提高增益 PI、矩阵 PI 加逐路截断，以及矩阵 PI 加有界分配。双环恢复阈值为 0.1 dB，单环默认阈值为 1 dB；恢复时间为零表示未超出阈值。双环恢复时间为 `null` 且删失标志为 `true` 表示 2 ms 窗口内未恢复。

## 已知实现边界

1. 双环误差积分原实现采用 4 ≤ t < 6 ms 的采样掩码，再作梯形积分，末点为 5.99 ms。补齐最后 10 μs 后，标称独立 PI / 受限方案由 32.586863 / 12.456973 变为 32.588178 / 12.457572 pm·ms；降幅仍四舍五入为 61.77%，改善组数仍为 83。附加程序同时保留两种口径。
2. 论文基线中的单环 `settling_us()` 对未恢复样本可能误报有限时间。v1.1.0 已修复：窗口内未恢复返回 `None`（JSON 为 `null`），无越界返回 0；空窗口或非有限观测报错。现有标称闭环和 200 组结果不变。扩展样本时应单独统计删失比例。
3. 受限方案相对提高增益 PI 仅在 33/100 组具有更低积分，相对矩阵 PI 加截断在 97/100 组数值一致。比较应同时考虑噪声、延迟与功率约束。
4. 数据复算与独立公式核对只能说明模型内一致性，不能替代真实热矩阵、探测器噪声、工艺参数及链路实验验证。

## 图形源码

`plot_paper.py` 输出九组 PDF、SVG 和 PNG；保存数据不被改写。TikZ 功能图的 `diagram_preamble.tex` 放入中文 LaTeX 导言区，`diagram_single.tex` 或 `diagram_dual.tex` 放入正文。无需安装或读取本机技能目录即可运行。
