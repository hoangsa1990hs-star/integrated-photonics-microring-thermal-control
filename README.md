# 集成光子学课程论文：双微环滤波与温漂补偿

课程论文配套代码、仿真数据与图表。

[![运行检查](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions/workflows/verify.yml/badge.svg)](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions/workflows/verify.yml)

本仓库保存集成光子学课程论文《面向 CW-WDM 光互连的双微环滤波与温漂补偿——等带宽级联与受限热解耦的联合设计》的配套材料，包括仿真程序、计算参数、数据、图表和运行说明。

论文围绕 CW-WDM 光互连中的微环滤波和温漂问题，分析等带宽双微环级联、失谐估计及受功率约束的热串扰补偿。仓库中的结果均来自所述模型的数值计算。

[运行方法](#运行方法) · [模型说明](docs/model.md) · [结果说明](docs/results.md) · [数据说明](docs/data-schema.md) · [详细运行说明](RUNNING.md) · [更新记录](CHANGELOG.md)

## 论文内容

微环可实现紧凑的波长选择，级联会使带宽变窄，温度变化和热串扰则会引起谐振偏移。论文讨论以下三个问题：

1. 如何在**组合带宽维持 30 GHz**的条件下减少累计邻道泄漏？
2. 如何用中间端与输出端的双探针读数，分别估计两环失谐？
3. 在加热功率为 **0–20 mW/环**的条件下，热矩阵解耦与有界分配何时有效、何时退化？

![单环、直接级联与等带宽级联的光谱比较](figures/06_equal_bandwidth_cascade.png)

*图：单环与双环级联的光谱仿真结果。归一化光谱用于比较带宽，绝对传输用于比较损耗。*

## 仿真结果

| 比较 | 给定模型下的结果 | 数据入口 |
|---|---|---|
| 等带宽双环 | 每环 46.618 GHz，组合 30 GHz | [光学指标](data/innovation_metrics.json) |
| 累计邻道泄漏 | 单环 −17.772 dB → 双环 −33.825 dB | [光谱数据](data/cascade_spectra.csv) |
| 标称局部扰动积分 | 相比独立 PI 降低 61.77% | [四种控制器指标](data/innovation_metrics.json) |
| 100 组配对试验 | 83 组优于独立 PI，33 组优于提高增益 PI | [全部 400 条记录](data/cascade_paired_100.csv) |
| 与矩阵 PI＋截断比较 | 97/100 组数值基本一致 | [比较与解释](docs/results.md) |

上述结果对应本文采用的参数、噪声、初态和扰动条件。级联、矩阵解耦及有界最小二乘均为已有方法。本文在这些方法的基础上，开展等带宽比较、可观测性分析和控制方案对比。

## 运行方法

需要 Python 3.11。使用虚拟环境安装固定依赖：

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

python -m pip install -r requirements.txt
python tools/check_repository.py
python tools/reproduce.py --mode smoke
```

`smoke` 运行物理不变量、独立优化器对照、论文标称回归与恢复时间边界测试。日志和 JSON 报告写入新建的 `build/` 子目录。

重新计算单环 200 组与双环 100 组配对试验、核对 23 份数据、检查公式与指标，并重新生成九组论文图：

```bash
python tools/reproduce.py --mode full
```

中文图形需要 Microsoft YaHei、Noto Sans CJK（优先 SC，兼容 JP/TC 字体面）、Noto Sans SC 或 SimHei。Ubuntu 可用 `sudo apt-get install fonts-noto-cjk`。快速测试不需要中文字体。计算仅使用 CPU。

每次运行生成独立目录，并检查仓库中的原始数据和图形是否保持不变。可以用 `--output build/my-run` 指定**尚不存在**的目录；程序不会覆盖已有目录。具体命令、单位与常见问题见 [运行说明](RUNNING.md)。

## 文件说明

| 入口 | 用途 |
|---|---|
| [simulate.py](simulate.py) | 单环周期光学模型、热状态及 PI 控制 |
| [innovation.py](innovation.py) | 等带宽级联、观测、热矩阵标定及四种控制器 |
| [plot_paper.py](plot_paper.py) | 根据已有数据生成九组论文图 |
| [tools/](tools/) | 运行仿真、比较计算结果、检查文件完整性 |
| [tests/](tests/) | 可执行物理约束、回归及边界测试 |
| [data/](data/) | 论文对应的参数、时序与完整样本 |
| [figures/](figures/) / [appendix_code/](appendix_code/) | PNG/PDF/SVG 数据图与 TikZ 示意图 |
| [audits/](audits/) | 公式与指标核查程序，以及 2026-12-09 的核查记录 |
| [docs/](docs/) | 模型、结果、数据和后续修改说明 |

## 版本说明

每次推送与拉取请求会触发 GitHub Actions：Windows、Linux、macOS 运行快速测试；Linux 另做完整复算、数据比较和绘图。各次运行的真实状态见 [Actions](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions)，日志及复算结果保留 14 天。

- **论文对应版本**：[`v1.0.0-coursework`](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/tree/v1.0.0-coursework)，对应论文引用的提交 `971b058c41ad92360083db40c809b673e74caeda`。
- **当前代码**：`main`，补充了运行说明和自动检查，并修正单环在观察窗内未恢复时的时间记录方式。论文原有数据和图表保持不变。
- 后续若修改参数或补充计算，需保留相应参数、随机种子与输出，并记录结果变化。具体步骤见 [修改说明](CONTRIBUTING.md)。

## 作者与来源

作者：冯文喆｜物理科学与工程学院。引用本仓库的代码或数据时，请注明所用版本和提交号；引用信息见 [CITATION.cff](CITATION.cff)。

产业规格、理论文献及绘图样式来源见 [SOURCE_NOTES.md](SOURCE_NOTES.md)。模型、代码与说明使用 OpenAI Codex 辅助编写并实际执行；个人复核记录随课程支撑材料单独保存。原始文献全文、含学号的论文和本机缓存未公开上传。

当前尚未指定开源许可证；引用方式与再分发权限不同，详见 [RIGHTS.md](RIGHTS.md)。
