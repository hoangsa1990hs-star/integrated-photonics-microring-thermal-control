"""Equal-bandwidth cascade design and paired thermal-control ablations.

This is a course-level design extension, not a claim that cascades or matrix
decoupling were invented here. Run after/independently of simulate.py.
"""
import json
import numpy as np
from scipy.optimize import brentq
import matplotlib.pyplot as plt
import simulate as base

DATA=base.DATA; FIG=base.FIG
BW=2*base.FSR_GHZ/np.pi*np.arcsin(
    np.sin(np.pi*30/(2*base.FSR_GHZ))/np.sqrt(np.sqrt(2)-1))
H=BW*1e9*base.LAM**2/(2*base.C*1e9)
ETA=.1; RHO=.6; TS=10e-6; KP=20.; KI=2e5
PROBE=.04; SIGMA=.001; TAP=.01; ROUTE_DB=.2
GAMMA=(1-TAP)*10**(-ROUTE_DB/10)
METHODS=['independent','boosted','decoupled','constrained']
LABELS=['Independent PI','Boosted independent PI','Matrix PI + clipping','Matrix PI + box allocation']
COLORS=[base.RED,base.GOLD,'#8064a2',base.BLUE]

def box_allocate(g,target):
    """Exact 2D bounded least squares by enumerating interior and four edges."""
    unconstrained=np.linalg.solve(g,target)
    if np.all((unconstrained>=0)&(unconstrained<=20)):return unconstrained
    candidates=[]
    for fixed in range(2):
        free=1-fixed
        for boundary in [0.,20.]:
            p=np.zeros(2);p[fixed]=boundary
            p[free]=np.clip(np.dot(g[:,free],target-g[:,fixed]*boundary)/np.dot(g[:,free],g[:,free]),0,20)
            candidates.append(p)
    return min(candidates,key=lambda p:np.sum((g@p-target)**2))

def gain_matrix(rho=.6,eta1=.1,eta2=.1):
    return np.array([[eta1,rho*np.sqrt(eta1*eta2)],
                     [rho*np.sqrt(eta1*eta2),eta2]])

def observe(x,rng,sigma=SIGMA,bw=BW):
    """Read two pilot wavelengths at intermediate and output monitors.

    Calibrated monitor readings are normalized to ORIGINAL pilot input power.
    Ring 2 is inferred by division by the measured intermediate power; this
    retains upstream-filter noise amplification. Tap detector responsivity and
    power scaling have been calibrated out; sigma is an assumed postcalibration
    noise floor, not a detector-noise prediction.
    """
    plus=base.drop_nm(PROBE-np.asarray(x),b=bw)
    minus=base.drop_nm(-PROBE-np.asarray(x),b=bw)
    mid=np.array([plus[0],minus[0]])+rng.normal(0,sigma,2)
    end=GAMMA*np.array([plus[0]*plus[1],minus[0]*minus[1]])+rng.normal(0,sigma,2)
    d2=end/np.maximum(GAMMA*mid,1e-5)
    powers=np.stack([mid,d2])
    ratios=(powers[:,0]-powers[:,1])/np.maximum(np.sum(powers,axis=1),1e-5)
    return ratios*(H*H+PROBE*PROBE)/(2*PROBE)

def calibrate(g,seed=20261280):
    """Simulated quasi-static +/-0.05 mW calibration, 256 averaged readouts."""
    rng=np.random.default_rng(seed); delta=.05; estimated=np.zeros((2,2))
    for j in range(2):
        eplus=np.mean([observe(g[:,j]*delta,rng) for _ in range(256)],axis=0)
        eminus=np.mean([observe(-g[:,j]*delta,rng) for _ in range(256)],axis=0)
        estimated[:,j]=(eplus-eminus)/(2*delta)
    return estimated

def run(method,g=None,ghat=None,tau=(100e-6,100e-6),s=(.06,.06),bw=BW,
        seed=20261290,sigma=SIGMA,delay=0,local=(2.,-2.)):
    g=gain_matrix() if g is None else np.asarray(g)
    ghat=g if ghat is None else np.asarray(ghat)
    t=np.arange(801)*TS; temp=np.zeros((len(t),2))
    temp[t>=.001]=2.;temp[t>=.004]+=np.asarray(local)
    # Start from an ideal, already locked operating point in BOTH methods.
    # This is not a simulated two-ring acquisition algorithm.
    cold=np.array([-.8,-.8]);p0=np.linalg.solve(g,-cold)
    if np.any(p0<0) or np.any(p0>20): raise ValueError('Unreachable initial lock')
    if method=='independent':m=np.eye(2)
    elif method in ['decoupled','constrained']:m=ETA*np.linalg.inv(ghat)
    elif method=='boosted':
        rhat=.5*(ghat[0,1]/ghat[0,0]+ghat[1,0]/ghat[1,1])
        m=np.eye(2)/(1-rhat)
    else:raise ValueError(method)
    invm=np.linalg.inv(m); rng=np.random.default_rng(seed)
    x=np.zeros((len(t),2));p=np.zeros_like(x);eh=np.zeros_like(x)
    integ=np.zeros(2); z=np.exp(-TS/np.asarray(tau)); sat=np.zeros(len(t),bool)
    for k in range(len(t)):
        eh[k]=observe(x[k],rng,sigma,bw)
        e=eh[max(0,k-delay)]
        u=-KP*e+integ;raw=p0+m@u
        p[k]=box_allocate(ghat,ghat@p0+ETA*u) if method=='constrained' else np.clip(raw,0,20)
        sat[k]=bool(np.any(np.abs(raw-p[k])>1e-9))
        integ+=-KI*TS*e + 1e4*TS*(invm@(p[k]-raw))
        if k+1<len(t):x[k+1]=z*x[k]+(1-z)*(cold+np.asarray(s)*temp[k]+g@p[k])
    h=bw*1e9*base.LAM**2/(2*base.C*1e9)
    loss=np.sum(10*np.log10(1+(x/h)**2),axis=1)
    window=(t>=.004)&(t<.006); ix=np.where(window)[0]
    bad=ix[loss[ix]>.1]
    recovery=0. if not len(bad) else None if bad[-1]==ix[-1] else float((t[bad[-1]+1]-.004)*1e6)
    late=t>=.006
    metrics=dict(peak_excess_dB=float(np.max(loss)),
       differential_peak_dB=float(np.max(loss[window])),
       differential_IAE_pm_ms=float(np.trapezoid(np.sum(np.abs(x[window]),axis=1)*1e3,t[window]*1e3)),
       recovery_to_0p1dB_us=recovery,
       recovery_censored_at_2ms=bool(recovery is None),
       late_rms_pm=float(np.sqrt(np.mean(x[late]**2))*1e3),
       power_ripple_std_mW=float(np.sqrt(np.mean(np.var(p[late],axis=0)))),
       mean_total_heater_mW=float(np.mean(np.sum(p,axis=1))),
       max_power_mW=float(np.max(p)),min_power_mW=float(np.min(p)),
       saturation_fraction=float(np.mean(sat)),
       late_mean_excess_dB=float(np.mean(loss[late])))
    return dict(t=t,temp=temp,x=x,p=p,estimated=eh,loss=loss,metrics=metrics)

def spectrum_summary(b,n):
    fwhm=2*brentq(lambda f:(base.periodic(f,b=b)[0]/base.periodic(0,b=b)[0])**n-.5,0,100)
    j=np.array([-3,-2,-1,1,2,3,4]);p0=base.periodic(0,b=b)[0]**n
    return dict(per_ring_GHz=float(b),composite_GHz=float(fwhm),
        internal_peak_loss_dB=float(-10*np.log10(p0)),
        total_crosstalk_dB=float(10*np.log10(np.sum((base.periodic(200*j,b=b)[0]/base.periodic(0,b=b)[0])**n))),
        adjacent_rejection_dB=float(-10*np.log10((base.periodic(200,b=b)[0]/base.periodic(0,b=b)[0])**n)))

def main():
    # Independent optimizer and sensor Jacobian checks, including saturated cases.
    from scipy.optimize import lsq_linear
    rng_check=np.random.default_rng(1024);worst=0.
    for _ in range(100):
        gg=gain_matrix(rng_check.uniform(0,.85),*rng_check.uniform(.08,.12,2))
        target=rng_check.uniform(-1,4,2);pp=box_allocate(gg,target)
        ref=lsq_linear(gg,target,bounds=(0,20),tol=1e-12)
        gap=abs(np.sum((gg@pp-target)**2)-2*ref.cost);worst=max(worst,gap)
        assert gap<1e-8 and np.all((pp>=0)&(pp<=20))
    derivative=np.column_stack([(observe(np.eye(2)[i]*1e-6,rng_check,0)-observe(-np.eye(2)[i]*1e-6,rng_check,0))/2e-6 for i in range(2)])
    assert np.allclose(derivative,np.eye(2),atol=1e-7)
    spec=[spectrum_summary(30,1),spectrum_summary(30,2),spectrum_summary(BW,2)]
    assert abs(spec[2]['composite_GHz']-30)<1e-7
    assert spec[2]['total_crosstalk_dB']<spec[0]['total_crosstalk_dB']
    g=gain_matrix();ghat=calibrate(g)
    r=[run(m,g,ghat) for m in METHODS]
    assert np.max(np.abs(r[2]['x']-r[3]['x']))<1e-10
    for method,v in zip(METHODS,r):
        base.writecsv('cascade_'+method+'.csv',
          ['time_s','temperature1_K','temperature2_K','detuning1_nm','detuning2_nm','power1_mW','power2_mW','estimate1_nm','estimate2_nm','cascade_excess_loss_dB'],
          [v['t'],*v['temp'].T,*v['x'].T,*v['p'].T,*v['estimated'].T,v['loss']])
    delta=np.linspace(-400,400,8001)
    fig,ax=plt.subplots(1,2,figsize=(10.3,3.7))
    curves=[]
    for b,n,label,col in [(30,1,'Single ring: 30 GHz',base.RED),(30,2,'Naive cascade: 30 GHz/ring',base.GOLD),(BW,2,'Equal-bandwidth cascade',base.BLUE)]:
        d=base.periodic(delta,b=b)[0]**n
        ax[0].plot(delta,10*np.log10(d),color=col,label=label)
        ax[1].plot(delta,10*np.log10(d/d.max()),color=col,label=label)
        curves.append(d)
    ax[0].set(xlabel='Frequency detuning (GHz)',ylabel='Drop power / input power (dB)',ylim=(-60,1));ax[0].legend(fontsize=7)
    ax[1].set(xlabel='Frequency detuning (GHz)',ylabel='Normalized transmission (dB)',xlim=(-35,35),ylim=(-10,1));ax[1].axhline(-10*np.log10(2),color='gray',ls='--')
    fig.tight_layout();base.savefig(fig,'06_equal_bandwidth_cascade')
    base.writecsv('cascade_spectra.csv',['detuning_GHz','single_30GHz','cascade_30GHz_per_ring','cascade_equal_bandwidth'],[delta,*curves])
    fig,ax=plt.subplots(2,2,figsize=(10.3,6.7))
    for v,label,col in zip(r,LABELS,COLORS):
        q=(v['t']>=.0039)&(v['t']<=.0049)
        ax[0,0].plot((v['t'][q]-.004)*1e6,v['loss'][q],color=col,label=label)
        ax[0,1].plot((v['t'][q]-.004)*1e6,(v['x'][q,0]-v['x'][q,1])*500,color=col)
        z=v['t']>=.006
        ax[1,0].plot((v['t'][z]-.006)*1e3,v['p'][z,0]-np.mean(v['p'][z,0]),color=col,alpha=.8)
    ax[0,0].set(xlabel='Time from local step (us)',ylabel='Cascade excess loss (dB)');ax[0,0].legend(fontsize=7)
    ax[0,1].set(xlabel='Time from local step (us)',ylabel='Differential detuning (pm)')
    ax[1,0].set(xlabel='Time in late window (ms)',ylabel='Ring-1 heater ripple (mW)')
    ax[1,1].bar(['PI','Boosted','Matrix','Box'],[v['metrics']['differential_IAE_pm_ms'] for v in r],color=COLORS)
    ax[1,1].set(ylabel='Local-step IAE (pm ms)')
    fig.tight_layout();base.savefig(fig,'07_coupled_control_ablation')

    rho_rows=[]
    for rho in np.linspace(0,.8,9):
        gg=gain_matrix(rho);hh=calibrate(gg,20261280)
        for method in METHODS:
            v=run(method,gg,hh)
            rho_rows.append([rho,method,v['metrics']['differential_IAE_pm_ms'],v['metrics']['late_rms_pm'],v['metrics']['power_ripple_std_mW'],v['metrics']['saturation_fraction']])
    with (DATA/'cascade_coupling_sweep.csv').open('w',encoding='utf-8',newline='') as f:
        import csv
        w=csv.writer(f);w.writerow(['rho','method','IAE_pm_ms','late_rms_pm','power_ripple_mW','saturation_fraction']);w.writerows(rho_rows)

    rng=np.random.default_rng(20261301);sample_rows=[]
    for i in range(100):
        rho=rng.uniform(.2,.7);etas=rng.uniform(.08,.12,2);gg=gain_matrix(rho,*etas)
        hh=gg*(1+rng.uniform(-.1,.1,(2,2)))
        tau=rng.uniform(75e-6,150e-6,2);s=rng.uniform(.045,.075,2);bw=rng.uniform(.95,1.05)*BW
        local=[(2.,-2.),(2.,0.),(.5,1.5)][i%3]
        for method in METHODS:
            v=run(method,gg,hh,tau,s,bw,seed=20261400+i,local=local)
            a=v['metrics'];sample_rows.append([i,method,rho,*etas,*tau,*s,bw,*local,*hh.flatten(),a['differential_IAE_pm_ms'],a['peak_excess_dB'],a['late_rms_pm'],a['power_ripple_std_mW'],a['saturation_fraction']])
    with (DATA/'cascade_paired_100.csv').open('w',encoding='utf-8',newline='') as f:
        import csv
        w=csv.writer(f);w.writerow(['trial','method','rho','eta1','eta2','tau1_s','tau2_s','S1_nm_K','S2_nm_K','per_ring_GHz','local1_K','local2_K','Ghat11','Ghat12','Ghat21','Ghat22','IAE_pm_ms','peak_dB','late_rms_pm','power_ripple_mW','saturation_fraction']);w.writerows(sample_rows)
    iae=np.array([row[16] for row in sample_rows]).reshape(100,len(METHODS))
    ratio=iae[:,3]/iae[:,0]
    delay_rows=[]
    for delay in [0,1,2,3,4,5]:
        for method in METHODS:
            v=run(method,g,ghat,delay=delay)
            delay_rows.append([delay*TS*1e6,method,v['metrics']['peak_excess_dB'],v['metrics']['late_mean_excess_dB']])
    with (DATA/'cascade_delay_sweep.csv').open('w',encoding='utf-8',newline='') as f:
        import csv
        w=csv.writer(f);w.writerow(['readout_delay_us','method','peak_dB','late_mean_dB']);w.writerows(delay_rows)
    fig,ax=plt.subplots(1,3,figsize=(11.2,3.4))
    for j,(method,label,col) in enumerate(zip(METHODS,LABELS,COLORS)):
        rows=[x for x in rho_rows if x[1]==method]
        ax[0].plot([x[0] for x in rows],[x[2] for x in rows],'-o',color=col,ms=3,label=label)
        rows=[x for x in delay_rows if x[1]==method]
        ax[2].semilogy([x[0] for x in rows],[max(x[3],1e-8) for x in rows],'-o',color=col,ms=3)
    ax[0].set(xlabel='Thermal crosstalk coefficient',ylabel='Local-step IAE (pm ms)');ax[0].legend(fontsize=6)
    ax[1].hist(ratio,bins=12,color=base.BLUE,edgecolor='white');ax[1].axvline(1,color='gray',ls='--')
    ax[1].set(xlabel='IAE ratio: box / independent',ylabel='Count of paired cases')
    ax[2].set(xlabel='Readout delay (us)',ylabel='Late mean excess loss (dB)')
    fig.tight_layout();base.savefig(fig,'08_robustness_tradeoffs')
    # Deliberately unreachable differential thermal load exposes simple clipping.
    stress=[run(m,gain_matrix(.8),calibrate(gain_matrix(.8))) for m in METHODS]
    for method,v in zip(METHODS,stress):
        base.writecsv('cascade_unreachable_'+method+'.csv',
          ['time_s','detuning1_nm','detuning2_nm','power1_mW','power2_mW','cascade_excess_loss_dB'],
          [v['t'],*v['x'].T,*v['p'].T,v['loss']])
    fig,ax=plt.subplots(1,2,figsize=(10.3,3.5))
    for v,label,col in zip(stress,LABELS,COLORS):
        ax[0].plot(v['t']*1e3,v['loss'],color=col,label=label)
        ax[1].plot(v['t']*1e3,np.sqrt(np.sum(v['x']**2,axis=1))*1e3,color=col)
    ax[0].set(xlabel='Time (ms)',ylabel='Cascade excess loss (dB)');ax[0].legend(fontsize=7)
    ax[1].set(xlabel='Time (ms)',ylabel='Residual detuning norm (pm)')
    fig.tight_layout();base.savefig(fig,'09_bounded_allocation')
    summary=dict(per_ring_bandwidth_GHz=BW,structures=spec,
       additional_route_monitor_loss_dB=ROUTE_DB-20*np.log10(1-TAP),
       cascade_peak_including_route_monitor_dB=spec[2]['internal_peak_loss_dB']+ROUTE_DB-20*np.log10(1-TAP),
       actual_G_nm_mW=g.tolist(),calibrated_G_nm_mW=ghat.tolist(),
       calibration_relative_frobenius_error=float(np.linalg.norm(ghat-g)/np.linalg.norm(g)),
       gain_matrix_condition=float(np.linalg.cond(g)),nominal={m:v['metrics'] for m,v in zip(METHODS,r)},
       nominal_IAE_reduction_percent=float(100*(1-r[3]['metrics']['differential_IAE_pm_ms']/r[0]['metrics']['differential_IAE_pm_ms'])),
       paired_cases=100,box_beats_independent_IAE_count=int(np.sum(ratio<1)),
       paired_IAE_ratio_median=float(np.median(ratio)),paired_IAE_ratio_min=float(min(ratio)),paired_IAE_ratio_max=float(max(ratio)),
       paired_IAE_ratio_q10_q90=np.quantile(ratio,[.1,.9]).tolist(),
       stress_rho0p8={m:v['metrics'] for m,v in zip(METHODS,stress)},
       verification=dict(box_optimizer_max_objective_difference=worst,sensor_jacobian=derivative.tolist(),
         unconstrained_and_box_same_without_saturation=True,equal_bandwidth_checked=True),
       paired_peak_max_by_method=[float(max(row[17] for row in sample_rows if row[1]==m)) for m in METHODS],
       delay_sweep=delay_rows,
       assumptions=dict(ideal_locked_initialization=True,calibration_step_mW=.05,calibration_averages=256,
        monitor_noise_std=SIGMA,tap_fraction=TAP,route_loss_dB=ROUTE_DB,
        controller_Kp=KP,controller_Ki=KI,thermal_tau_us=[100,100],sample_period_us=10,
        nominal_temperature_steps_K=[[2,2],[2,-2]],baseline_not_claimed_globally_optimal=True))
    (DATA/'innovation_metrics.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
