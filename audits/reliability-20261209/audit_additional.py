"""Additional checks using the unmodified models copied into ./rerun.

These repetitions probe seeds, pairing and integration definitions. They are
not an independent physical-model validation. Original manuscript/data untouched.
"""
from pathlib import Path
import json,csv,sys
import numpy as np

A=Path(__file__).resolve().parent
R=A.parents[1]
sys.path.insert(0,str(A/'rerun'))
import innovation as model
import simulate as single

with (R/'data/cascade_paired_100.csv').open(encoding='utf8') as f:
    rows=list(csv.DictReader(f))
trials={}
for v in rows:
    trials.setdefault(int(v['trial']),{})[v['method']]=v
iae=np.array([[float(trials[i][m]['IAE_pm_ms']) for m in model.METHODS] for i in sorted(trials)])
comparison={}
for index,name in [(0,'independent'),(1,'boosted'),(2,'decoupled')]:
    ratio=iae[:,3]/iae[:,index]
    comparison[name]=dict(strictly_lower=int(np.sum(ratio<1-1e-10)),
        equivalent=int(np.sum(np.abs(ratio-1)<=1e-10)),
        higher=int(np.sum(ratio>1+1e-10)),median_ratio=float(np.median(ratio)))
full=[]
for i,group in sorted(trials.items()):
    v=group['independent']
    g=model.gain_matrix(float(v['rho']),float(v['eta1']),float(v['eta2']))
    gh=np.array([[float(v['Ghat11']),float(v['Ghat12'])],[float(v['Ghat21']),float(v['Ghat22'])]])
    tau=(float(v['tau1_s']),float(v['tau2_s']))
    s=(float(v['S1_nm_K']),float(v['S2_nm_K']))
    vals=[]
    for method in model.METHODS:
        out=model.run(method,g,gh,tau,s,float(v['per_ring_GHz']),
            seed=20261400+i,local=(float(v['local1_K']),float(v['local2_K'])))
        mask=(out['t']>=.004)&(out['t']<=.006)
        vals.append(float(np.trapezoid(np.abs(out['x'][mask]).sum(axis=1)*1000,out['t'][mask]*1000)))
    full.append(vals)
full=np.array(full)
seed_rows=[]
g=model.gain_matrix()
for i in range(30):
    gh=model.calibrate(g,seed=20270000+i)
    metrics=[model.run(m,g,gh,seed=20271000+i)['metrics'] for m in model.METHODS]
    seed_rows.append(dict(trial=i,
        reduction_percent=100*(1-metrics[3]['differential_IAE_pm_ms']/metrics[0]['differential_IAE_pm_ms']),
        independent_recovery_us=metrics[0]['recovery_to_0p1dB_us'],
        constrained_recovery_us=metrics[3]['recovery_to_0p1dB_us'],
        calibration_error=np.linalg.norm(gh-g)/np.linalg.norm(g)))
summary={'original_paired_comparisons':comparison,
 'full_interval_paired_improved':int(np.sum(full[:,3]<full[:,0])),
 'maximum_IAE_endpoint_change_percent':float(np.max(100*(full/iae-1))),
 'median_IAE_endpoint_change_percent':float(np.median(100*(full/iae-1))),
 'new_noise_seeds':30,
 'nominal_improvement_range_percent':[min(x['reduction_percent'] for x in seed_rows),max(x['reduction_percent'] for x in seed_rows)],
 'nominal_improvement_mean_percent':float(np.mean([x['reduction_percent'] for x in seed_rows])),
 'independent_recovery_range_us':[min(x['independent_recovery_us'] for x in seed_rows),max(x['independent_recovery_us'] for x in seed_rows)],
 'constrained_recovery_range_us':[min(x['constrained_recovery_us'] for x in seed_rows),max(x['constrained_recovery_us'] for x in seed_rows)],
 'calibration_relative_error_range':[min(x['calibration_error'] for x in seed_rows),max(x['calibration_error'] for x in seed_rows)]}
# A bounded observation window must not masquerade as a measured recovery.
t=np.arange(1201)*1e-5
never_recovered={'t':t,'loss':np.ones_like(t)*2}
latent={'test':'loss remains 2 dB throughout the entire observation window',
        'single_helper_returns_us':single.settling_us(never_recovered),
        'recovery_censored':single.settling_us(never_recovered) is None,
        'correct_interpretation':'censored: not recovered within the 2 ms observation window',
        'current_published_200_samples_affected':False}
assert latent['recovery_censored'], 'Never-recovered samples must be censored'
(A/'additional_checks.json').write_text(json.dumps(
    dict(summary=summary,noise_seed_cases=seed_rows,full_interval_paired_IAE=full.tolist(),
         latent_recovery_issue=latent),ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(dict(summary=summary,latent_recovery_issue=latent),ensure_ascii=False,indent=2))
