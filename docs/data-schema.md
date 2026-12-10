# 数据文件与字段说明

本索引由发布数据的真实表头和行数生成。全部数据来自模型计算。

## 单位与标记

| 字段/后缀 | 单位或含义 |
|---|---|
| time_s、tau*_s | 秒 |
| _nm、_pm | nm、pm；1 nm = 1000 pm |
| _K、_nm_K | 相对温差 K、热灵敏度 nm/K |
| _mW、heater_nm_mW、eta1/eta2、Ghat* | 功率 mW；后三类热增益为 nm/mW |
| _GHz | GHz；detuning_GHz 是相对中心的频率偏移 |
| _dB、peak_dB、late_mean_dB | dB；附加损耗相对对准峰值 |
| IAE_pm_ms | 两环绝对失谐之和对时间积分，pm·ms |
| *_us | 微秒 |
| rho、saturation_fraction | 无量纲热串扰系数、饱和样本比例 |
| drop_*、through_*、single_30GHz、cascade_*（光谱列） | 归一化入射功率的线性功率比 |
| trial | 从 0 起的样本序号；同序号四种控制器配对 |
| method | independent / boosted / decoupled / constrained |
| 恢复时间 null | 窗口内未恢复（右删失），不等于窗口长度 |

单环 late 窗口为 8–12 ms，双环为 6–8 ms；阈值和积分端点见 [RUNNING.md](../RUNNING.md)。

## CSV 文件

### [bandwidth_tradeoff.csv](../data/bandwidth_tradeoff.csv)

361 行数据，4 列。

```text
bandwidth_GHz, adjacent_rejection_dB, temperature_tolerance_K, peak_loss_dB
```

### [cascade_boosted.csv](../data/cascade_boosted.csv)

801 行数据，10 列。

```text
time_s, temperature1_K, temperature2_K, detuning1_nm, detuning2_nm, power1_mW, power2_mW, estimate1_nm, estimate2_nm, cascade_excess_loss_dB
```

### [cascade_constrained.csv](../data/cascade_constrained.csv)

801 行数据，10 列。

```text
time_s, temperature1_K, temperature2_K, detuning1_nm, detuning2_nm, power1_mW, power2_mW, estimate1_nm, estimate2_nm, cascade_excess_loss_dB
```

### [cascade_coupling_sweep.csv](../data/cascade_coupling_sweep.csv)

36 行数据，6 列。

```text
rho, method, IAE_pm_ms, late_rms_pm, power_ripple_mW, saturation_fraction
```

### [cascade_decoupled.csv](../data/cascade_decoupled.csv)

801 行数据，10 列。

```text
time_s, temperature1_K, temperature2_K, detuning1_nm, detuning2_nm, power1_mW, power2_mW, estimate1_nm, estimate2_nm, cascade_excess_loss_dB
```

### [cascade_delay_sweep.csv](../data/cascade_delay_sweep.csv)

24 行数据，4 列。

```text
readout_delay_us, method, peak_dB, late_mean_dB
```

### [cascade_independent.csv](../data/cascade_independent.csv)

801 行数据，10 列。

```text
time_s, temperature1_K, temperature2_K, detuning1_nm, detuning2_nm, power1_mW, power2_mW, estimate1_nm, estimate2_nm, cascade_excess_loss_dB
```

### [cascade_paired_100.csv](../data/cascade_paired_100.csv)

400 行数据，21 列。

```text
trial, method, rho, eta1, eta2, tau1_s, tau2_s, S1_nm_K, S2_nm_K, per_ring_GHz, local1_K, local2_K, Ghat11, Ghat12, Ghat21, Ghat22, IAE_pm_ms, peak_dB, late_rms_pm, power_ripple_mW, saturation_fraction
```

### [cascade_spectra.csv](../data/cascade_spectra.csv)

8001 行数据，4 列。

```text
detuning_GHz, single_30GHz, cascade_30GHz_per_ring, cascade_equal_bandwidth
```

### [cascade_unreachable_boosted.csv](../data/cascade_unreachable_boosted.csv)

801 行数据，6 列。

```text
time_s, detuning1_nm, detuning2_nm, power1_mW, power2_mW, cascade_excess_loss_dB
```

### [cascade_unreachable_constrained.csv](../data/cascade_unreachable_constrained.csv)

801 行数据，6 列。

```text
time_s, detuning1_nm, detuning2_nm, power1_mW, power2_mW, cascade_excess_loss_dB
```

### [cascade_unreachable_decoupled.csv](../data/cascade_unreachable_decoupled.csv)

801 行数据，6 列。

```text
time_s, detuning1_nm, detuning2_nm, power1_mW, power2_mW, cascade_excess_loss_dB
```

### [cascade_unreachable_independent.csv](../data/cascade_unreachable_independent.csv)

801 行数据，6 列。

```text
time_s, detuning1_nm, detuning2_nm, power1_mW, power2_mW, cascade_excess_loss_dB
```

### [closed_loop.csv](../data/closed_loop.csv)

1201 行数据，6 列。

```text
time_s, ambient_delta_K, detuning_nm, heater_mW, estimated_detuning_nm, excess_loss_dB
```

### [open_loop.csv](../data/open_loop.csv)

1201 行数据，6 列。

```text
time_s, ambient_delta_K, detuning_nm, heater_mW, estimated_detuning_nm, excess_loss_dB
```

### [saturation.csv](../data/saturation.csv)

1201 行数据，6 列。

```text
time_s, ambient_delta_K, detuning_nm, heater_mW, estimated_detuning_nm, excess_loss_dB
```

### [sensitivity_200.csv](../data/sensitivity_200.csv)

200 行数据，11 列。

```text
trial, bandwidth_GHz, sensitivity_nm_K, heater_nm_mW, tau_us, loss_dB_cm, peak_excess_dB, late_peak_excess_dB, step_recovery_us, late_rms_pm, mean_power_mW
```

### [spectrum.csv](../data/spectrum.csv)

7001 行数据，4 列。

```text
detuning_GHz, drop_CMT, drop_periodic, through_periodic
```

## JSON 文件

| 文件 | 内容 |
|---|---|
| [checks.json](../data/checks.json) | 无源性、带宽与采样周期敏感性检查 |
| [environment.json](../data/environment.json) | 论文生成时的 Python、数值库、平台及种子 |
| [innovation_metrics.json](../data/innovation_metrics.json) | 双环结构、标定、四种控制器、配对试验和假设 |
| [metrics.json](../data/metrics.json) | 单环标称、敏感性和工程指标 |
| [parameters.json](../data/parameters.json) | 单环参数；双环参数另见 innovation.py 和 innovation_metrics.json |
