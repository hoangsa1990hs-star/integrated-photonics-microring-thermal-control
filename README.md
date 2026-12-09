# 双微环滤波与温漂补偿：课程论文代码

本仓库提供“面向 CW-WDM 光互连的双微环滤波与温漂补偿——等带宽级联与受限热解耦的联合设计”的数值模型、仿真数据、绘图程序、TikZ 源码及数值核查程序。

所有数据来自明确假设下的数值计算，并非器件实测、企业测试或工艺良率。模型采用有效光学参数和集中参数热响应。本文属于方向一的课程方案研究；既有级联、矩阵解耦与约束最小二乘原理不作为原创发明。

## 快速运行

使用 Python 3.11，依赖版本记录在 `requirements.txt`。在仓库根目录执行：

```powershell
python -m pip install -r requirements.txt
python simulate.py
python innovation.py
python plot_paper.py
```

Windows 可用 `py -3.11` 替代 `python`。前两份脚本会覆盖各自的计算输出，最后一份脚本生成论文图形。只重绘图形时，单独运行 `plot_paper.py` 即可。中文图形需要 Microsoft YaHei、Noto Sans CJK SC、Noto Sans SC 或 SimHei；不需要商业仿真软件或 GPU。

## 核查随附数据

无需先覆盖仓库中已有的结果。以下步骤复制模型至独立目录，再重新计算并核查；复算过程一般需要几十秒到数分钟：

```powershell
python audits/reliability-20261209/prepare_audit.py
python audits/reliability-20261209/rerun/simulate.py
python audits/reliability-20261209/rerun/innovation.py
python audits/reliability-20261209/audit_numeric.py
python audits/reliability-20261209/audit_additional.py
```

`numeric_checks.json` 记录保存数据与复算结果的比较、独立复振幅传输公式、状态方程和功率约束核验。`additional_checks.json` 记录全部控制基线比较、积分端点和不同噪声种子的补充检查。固定随机种子下的最后几位数值仍可能因数值库或平台差异变化。

## 文件与正文对应

| 文件或目录 | 内容 |
|---|---|
| `simulate.py` | 单环光学传输、热状态、双探针 PI 及 200 组参数试验，对应正文第 2 节和第 4.2 节 |
| `innovation.py` | 等带宽双环、热矩阵标定、四种控制器与 100 组配对试验，对应第 3 节和第 4.3 节 |
| `plot_paper.py` | 从 CSV/JSON 生成九组论文数据图 |
| `data/` | 参数、环境、光谱、时序和指标文件 |
| `figures/`、`figure_data/` | PDF/SVG/PNG 图形、解析曲线与绘图记录 |
| `appendix_code/` | 两张功能示意图的完整 TikZ 源码和配色依赖 |
| `audits/reliability-20261209/` | 隔离复算、独立公式及附加数值核查 |
| `RUNNING.md` | 参数、随机种子、数据单位和指标说明 |
| `SOURCE_NOTES.md` | 文献来源及使用范围 |
| `数据可靠性核查报告.md` | 主要核查结论与实现边界 |
| `FILE_MANIFEST.json` | 发布文件大小与 SHA-256 清单 |

## 结果与适用范围

等带宽双环的每环带宽约为 46.618 GHz，组合带宽为 30 GHz，累计邻道泄漏约为 −33.825 dB。标称受限控制相对独立 PI 的误差积分降幅为 61.77%。这些数值只描述所给模型和工况。

完整配对比较中，受限方案在 83/100 组优于独立 PI、33/100 组优于提高增益 PI；与矩阵 PI 加逐路截断在 97/100 组数值上基本一致。不能据此声称全面优于其他控制器。积分端点和单环未恢复情形的实现边界详见运行说明及可靠性报告。

## 来源与工作记录

代码、模型推导及说明文稿采用 OpenAI Codex 辅助编写，模型在本机实际执行并核查。引用论文的实验曲线及全文不包含在仓库中。柔和绘图样式的配色与派生算法来源见 `SOURCE_NOTES.md`；该绘图算法包含根据 academic-figure 技能改写的实现，不宣称全部代码均无外部参考。

仓库提供科研计算支撑材料；含姓名学号的论文、个人工作登记、历史版本及本机缓存保留在本地。
