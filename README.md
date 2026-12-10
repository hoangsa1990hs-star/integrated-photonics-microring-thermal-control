# 双微环滤波与温漂补偿

**Dual-microring filtering and thermal control · 集成光子学课程研究项目**

[![Reproducibility](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions/workflows/verify.yml/badge.svg)](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions/workflows/verify.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB)
![Study](https://img.shields.io/badge/study-numerical_simulation-8097AA)

面向 CW-WDM 光互连，研究**等带宽双微环级联**与**受功率约束的热串扰补偿**。仓库包含物理模型、完整参数试验、绘图代码与可执行核查，配套课程论文《面向 CW-WDM 光互连的双微环滤波与温漂补偿——等带宽级联与受限热解耦的联合设计》。

A reproducible numerical study of equal-bandwidth microring cascades, dual-probe detuning observation, and bounded thermal control. The data are model simulations; device measurements are outside this project's scope.

[快速运行](#快速运行) · [模型与假设](docs/model.md) · [结果与证据](docs/results.md) · [数据字典](docs/data-schema.md) · [运行详解](RUNNING.md) · [版本记录](CHANGELOG.md)

## 研究问题

微环可以提供紧凑的波长选择，但级联会压窄带宽，温度变化和热串扰又会导致谐振偏移。本项目比较三个相互关联的设计问题：

1. 如何在**组合带宽维持 30 GHz**的条件下减少累计邻道泄漏？
2. 如何用中间端与输出端的双探针读数，分别估计两环失谐？
3. 在加热功率为 **0–20 mW/环**的条件下，热矩阵解耦与有界分配何时有效、何时退化？

![单环、直接级联与等带宽级联的光谱比较](figures/06_equal_bandwidth_cascade.png)

*图：原始周期传输模型的实际计算结果。归一化光谱用于比较带宽，绝对传输用于比较损耗。*

## 主要结果

| 比较 | 给定模型下的结果 | 数据入口 |
|---|---|---|
| 等带宽双环 | 每环 46.618 GHz，组合 30 GHz | [光学指标](data/innovation_metrics.json) |
| 累计邻道泄漏 | 单环 −17.772 dB → 双环 −33.825 dB | [光谱数据](data/cascade_spectra.csv) |
| 标称局部扰动积分 | 相比独立 PI 降低 61.77% | [四种控制器指标](data/innovation_metrics.json) |
| 100 组配对试验 | 83 组优于独立 PI，33 组优于提高增益 PI | [全部 400 条记录](data/cascade_paired_100.csv) |
| 与矩阵 PI＋截断比较 | 97/100 组数值基本一致 | [比较与解释](docs/results.md) |

这些结果依赖所给参数、噪声、初态和扰动。级联、矩阵解耦及有界最小二乘是已有方法；本项目的课程研究工作是把它们组合起来，进行等带宽比较、可观测性分析及完整消融验证。

## 快速运行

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

完整重算单环 200 组与双环 100 组配对试验、核对 23 份数据、执行独立公式审计，并重绘九组论文图：

```bash
python tools/reproduce.py --mode full
```

中文图形需要 Microsoft YaHei、Noto Sans CJK（优先 SC，兼容 JP/TC 字体面）、Noto Sans SC 或 SimHei。Ubuntu 可用 `sudo apt-get install fonts-noto-cjk`。快速测试不需要中文字体。计算仅使用 CPU。

每次运行生成独立目录，并检查仓库中原始数据和图形的哈希保持不变。可以用 `--output build/my-run` 指定**尚不存在**的目录；已有目录会被拒绝，避免覆盖证据。更多命令、单位与故障排查见 [RUNNING.md](RUNNING.md)。

## 项目结构

| 入口 | 用途 |
|---|---|
| [simulate.py](simulate.py) | 单环周期光学模型、热状态及 PI 控制 |
| [innovation.py](innovation.py) | 等带宽级联、观测、热矩阵标定及四种控制器 |
| [plot_paper.py](plot_paper.py) | 从已有数据生成材料柔和风格的九组科研图 |
| [tools/](tools/) | 隔离复算、跨平台数值比较、文件完整性核验 |
| [tests/](tests/) | 可执行物理约束、回归及边界测试 |
| [data/](data/) | 论文对应的参数、时序与完整样本 |
| [figures/](figures/) / [appendix_code/](appendix_code/) | PNG/PDF/SVG 数据图与 TikZ 示意图 |
| [audits/](audits/) | 独立公式审计及 2026-12-09 的历史核查证据 |
| [docs/](docs/) | 模型、结果、数据字典和维护约定 |

## 自动验证与版本

每次推送与拉取请求会触发 GitHub Actions：Windows、Linux、macOS 运行快速测试；Linux 另做完整复算、数据比较和绘图。各次运行的真实状态见 [Actions](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/actions)，日志及复算结果保留 14 天。

- **论文基线**：[`v1.0.0-coursework`](https://github.com/hoangsa1990hs-star/integrated-photonics-microring-thermal-control/tree/v1.0.0-coursework)，对应论文引用的固定提交 `971b058c41ad92360083db40c809b673e74caeda`。
- **维护版**：`main`，增加运行与验证设施，并修复单环恢复时间的删失处理。论文基准数据继续保留。
- 新研究应保存新的参数、种子与输出，并在 [CHANGELOG.md](CHANGELOG.md) 记录结果变化。具体流程见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 引用、来源与工作归属

作者：冯文喆（WenZhe）｜物理科学与工程学院。引用本项目时请同时注明所用版本和提交号；仓库提供 [CITATION.cff](CITATION.cff)。本项目是课程研究代码，尚无 DOI 或正式发表记录。

产业规格、理论文献及绘图样式来源见 [SOURCE_NOTES.md](SOURCE_NOTES.md)。模型、代码与说明使用 OpenAI Codex 辅助编写并实际执行；个人复核记录随课程支撑材料单独保存。原始文献全文、含学号的论文和本机缓存未公开上传。

当前尚未指定开源许可证；引用方式与再分发权限不同，详见 [RIGHTS.md](RIGHTS.md)。
