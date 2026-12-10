# 来源核验与引用范围

访问日期：2026-12-08。所有定量仿真结果均来自本项目 `simulate.py` 与 `innovation.py` 的真实执行，不来自下列文献数据的复制。代码未依赖文献作者的源代码。

## 1. CW-WDM MSA Rev. 1.0：产业规格原始来源

- 官方规范页：https://cw-wdm.org/specifications/
- 官方 PDF：https://cw-wdm.org/?wpdmdl=2092
- 文件标题：CW-WDM MSA Technical Specifications Rev 1.0，2021-06-04。
- PDF 第 5 页 §1.1：适用 AI、光计算、机器学习和高密度共封装光学。
- 第 7 页 §2.1：不同 O 波段网格、最短波长的可选性及 AS 定义。
- 第 8 页表 2–1：9 nm 跨度的 8+1 网格；L0 为 230.6 THz/1300.05 nm；非可选 L−3 至 L4。
- 第 12 页表 2–5：该网格间隔 200 GHz，光源通道带宽 100 GHz。
- 第 12 页表 2–6：部分波长偏移/变化参数为 AS。
- 第 14–15 页 §3.5：网格定义。
- 边界：100 GHz 不是接收微环 3 dB 带宽；规范没有给出本文的 1 dB、20 dB、60 pm/K、20 mW 等自选指标。
- 证据保存：本机 `sources/cw_spec.pdf`、`sources/cw_spec.txt`；提交包提供页码和链接，不打包全文。

## 2. Ayar Labs SuperNova：产业产品实例

- 官方页面：https://ayarlabs.com/supernova/
- 本次访问文本说明最多 16 个波长、16 个端口，及 CW-WDM MSA 兼容性。
- 该页没有清楚标注发布日期，所以论文按无日期网页引用，标注访问日期。
- 使用范围：证明多波长外置光源是产业方案；不假定该产品使用本文微环或带宽，也不采用其营销能效数据作为本文结论。
- 证据保存：本机 `sources/ayar_supernova.html` 与 `.txt`。

## 3. Bogaerts 等：微环理论与工程背景

- W. Bogaerts et al., Silicon microring resonators, Laser & Photonics Reviews 6(1), 47–73 (2012).
- DOI：https://doi.org/10.1002/lpor.201100017
- 作者机构公开全文：https://www.photonics.intec.ugent.be/download/pub_3105.pdf
- 机构条目：https://www.photonics.intec.ugent.be/publications/publications.asp?ID=3105
- 核验范围：第 2 节传输理论、FSR 与色散；§3.6 调谐与修整；第 4 节滤波及带宽局限。文章页码 60–61 的热调谐讨论；第 4 节相关段落讨论热调谐只能加热及偏置功耗。
- 使用范围：理论结构、滤波取舍与热调谐机理；本文具体参数没有冒称逐项取自该综述。
- 证据保存：本机 `sources/bogaerts_2012.pdf` 与 `.txt`。

## 4. Jayatilleka 等：已有自动调谐实验

- H. Jayatilleka et al., Wavelength tuning and stabilization of microring-based filters using silicon in-resonator photoconductive heaters, Optics Express 23(19), 25084–25097 (2015).
- DOI：https://doi.org/10.1364/OE.23.025084
- PMID：26406708。
- 本次核验使用 Europe PMC 的完整书目和摘要记录：https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:26406708%20AND%20SRC:MED&format=json&resultType=core
- 摘要确认环内光电导加热器、一阶和二阶滤波器自动调谐，以及温度变化 5 °C、速度 0.28 °C/s、12.5 Gb/s 开放眼图的实验描述。
- 边界：本次未据全文核验其全部参数，不使用它作为本文双探针读出的实验依据，也不作速度优越性比较。
- 证据保存：本机 `sources/locking_2015.html`（内容为 API JSON）。

## 5. Wu 等（2025）：CPO 热管理进展

- S. Wu, S. Wen, H. He, et al., Simulation and experimental investigation of liquid-cooling thermal management for high-bandwidth co-packaged optics, Frontiers of Optoelectronics 18, 11 (2025).
- DOI：https://doi.org/10.1007/s12200-025-00156-4
- 全文：https://pmc.ncbi.nlm.nih.gov/articles/PMC12078904/
- 已核验开放全文 XML：https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12078904/fullTextXML
- 使用范围：CPO 的热管理背景、液冷与热仿真/测试路线。论文中没有把其封装热测试温度轨迹冒充本文输入，也没有把其结果作为本文微环实测。
- 证据保存：本机 `sources/cpo_thermal_2025.html`（内容为 XML）与 `.txt`。

## 6. Cohen 等（2024）：双组微谐振器、热串扰与控制先例

- Lucas M. Cohen, Kaiyi Wu, Karthik V. Myilswamy, Saleha Fatema, Navin B. Lingaraju, Andrew M. Weiner. Silicon photonic microresonator-based high-resolution line-by-line pulse shaping. Nature Communications 15, 7878 (2024).
- DOI：https://doi.org/10.1038/s41467-024-52051-9
- 开放全文：https://pmc.ncbi.nlm.nih.gov/articles/PMC11384782/
- 本次读取全文 XML：https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11384782/fullTextXML
- 核验 Results / SiP shaper design：输入/输出谐振器组、单谐振器约 1.3 GHz 线宽、组合通道约 900 MHz，以及热串扰导致对准困难。
- 核验 Introduction 与 Discussion：采用多外差/双梳光谱测量跟踪和调谐；讨论其他主动控制方式。
- 使用范围：确认级联微谐振器与热串扰控制已有先例，界定课程创新边界。该文不是本文 200 GHz 网格、46.618 GHz 线宽、探针方法或有界热分配的直接验证；没有复制原文图形或声称复现其器件。
- 本地证据：`sources/cohen_2024.xml` 和 `.txt`，全文不进入提交包。

## 深化版探索中未作为技术证据使用的条目

检索核验了 Teofilovic 等 JLT 2024 论文（DOI 10.1109/JLT.2024.3430504）的书目信息，但未取得其全文，因此未引用具体算法或性能。相关 DTU 候选链接和旧预印本下载链接失效，不作为正文依据。

## 其他未采用的检索内容

探索中部分 Intel 页面返回 403/404，部分检索结果不相关，另有一次候选 PDF 不是所需文章；这些没有被引用为证据。`sources/` 保存探索缓存用于追溯。提交包仅包含本清单及精选来源的清单哈希，避免将检索失败页面或错误候选混入支撑材料。

## 图表视觉修订的来源

`plot_paper.py` 是本任务新增的 AI 辅助绘图脚本，读取既有 CSV/JSON，不使用第三方图片或额外实验数据。双探针响应曲线按正文公式与已有参数计算，点列另存 `figure_data/dual_probe_response.csv`。其余曲线和样本均来自原始模型输出；逐图映射见 `figure_data/figure_checks.json`。

后续按用户要求采用 academic-figure 的 `materials-pastel` 参考风格。来源是用户此前提供并于 2026-12-08 保存的材料性能多面板参考图，样式条目为 `references/reference-image-styles.md`，原始 HEX 为 `references/reference-palettes.json`；派生线色算法改写自同一 skill 的 `scripts/reference_style.py` 并内联于本项目。参考图没有提供可核验的论文书目信息，故不推断其作者或期刊，也不将其列为本文技术证据。仅迁移柔和分类配色、细框、细线与面板排版；未复制参考图片、数据、统计标注或水印。
