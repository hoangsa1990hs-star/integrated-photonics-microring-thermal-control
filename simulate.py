"""Reproducible reduced-order microring design and thermal-control study.

All model parameters are design assumptions unless identified as CW-WDM grid data.
No measured data, fabrication yield, BER, or foundry-qualified geometry is claimed.
Run: python simulate.py   (Python 3.11+, numpy, scipy, matplotlib)
"""
from pathlib import Path
import csv, json, platform, sys
import numpy as np
import scipy
from scipy.optimize import brentq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'data'; FIG = ROOT/'figures'
DATA.mkdir(exist_ok=True); FIG.mkdir(exist_ok=True)
C = 299792458.0
F0 = 230.6e12                         # CW-WDM MSA Table 2-1 L0 (Hz)
LAM = C/F0*1e9                       # exact conversion; table rounds to 1300.05 nm
NG, R_UM, ALPHA_DB_CM = 4.2, 5.0, 3.0
B_GHZ, SPACING_GHZ = 30.0, 200.0
L_M = 2*np.pi*R_UM*1e-6
FSR_GHZ = C/(NG*L_M)/1e9
BI_GHZ = (C/NG)*(ALPHA_DB_CM*100*np.log(10)/10)/(2*np.pi)/1e9
H_NM = B_GHZ*1e9*LAM**2/(2*C*1e9)
ETA, S_NM_K, TAU = .1, .06, 100e-6
P_MAX, COLD = 20.0, -.8
KP, KI, DT = 20.0, 2e5, 10e-6
PROBE_NM, NOISE = .04, .001
SEED = 20261208

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
 'axes.spines.right':False,'figure.dpi':160,'savefig.bbox':'tight','axes.grid':True,
 'grid.alpha':.2,'pdf.fonttype':42,'ps.fonttype':42})
BLUE='#16697a'; RED='#c8553d'; GOLD='#ce9a23'

def savefig(fig, name):
    fig.savefig(FIG/(name+'.pdf')); fig.savefig(FIG/(name+'.png'),dpi=180); plt.close(fig)

def writecsv(name, headers, arrays):
    with (DATA/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(headers); w.writerows(zip(*arrays))

def drop_nm(x, b=B_GHZ, bi=BI_GHZ):
    h=b*1e9*LAM**2/(2*C*1e9)
    return ((b-bi)/b)**2/(1+(np.asarray(x)/h)**2)

def periodic(df, b=B_GHZ, alpha=ALPHA_DB_CM):
    a=10**(-alpha*L_M*100/20)
    ss=np.sin(np.pi*b/(2*FSR_GHZ))
    q=(np.sqrt(1+ss**2)-ss)**2
    t2=q/a
    if not 0<t2<1: raise ValueError('Unphysical coupler')
    den=(1-q)**2+4*q*np.sin(np.pi*np.asarray(df)/FSR_GHZ)**2
    drop=a*(1-t2)**2/den
    through=(t2+(a*np.sqrt(t2))**2-2*q*np.cos(2*np.pi*np.asarray(df)/FSR_GHZ))/den
    return drop,through,1-t2

def ambient(t, failure=False):
    if failure: return np.where(t>=.003,20.,0.)
    x=4*np.clip((t-.002)/.003,0,1)+2*(t>=.006)
    x+=np.where(t>=.008,.2*np.sin(2*np.pi*500*(t-.008)),0)
    return x

def simulate(seed=SEED, b=B_GHZ, s=S_NM_K, eta=ETA,tau=TAU,alpha=ALPHA_DB_CM,
             closed=True,failure=False,dt=DT,noise=NOISE):
    rng=np.random.default_rng(seed)
    t=np.arange(round(.012/dt)+1)*dt; temp=ambient(t,failure)
    bi=(C/NG)*(alpha*100*np.log(10)/10)/(2*np.pi)/1e9
    # Quasi-static startup scan: each command is held for >=5*tau in hardware.
    # This calculation uses settled DC values; scan cost is reported separately.
    scan=np.arange(0,P_MAX+.125,.25)
    p0=scan[np.argmax(drop_nm(COLD+eta*scan,b,bi))]
    x=np.zeros_like(t); p=np.zeros_like(t); e=np.zeros_like(t)
    x[0]=COLD+eta*p0; integral=0.; z=np.exp(-dt/tau)
    h0=H_NM
    for i in range(len(t)):
        plus=drop_nm(PROBE_NM-x[i],b,bi)+rng.normal(0,noise)
        minus=drop_nm(-PROBE_NM-x[i],b,bi)+rng.normal(0,noise)
        ratio=(plus-minus)/max(plus+minus,1e-9)
        # Local signed-detuning estimate from TWO observable pilot powers.
        e[i]=ratio*(h0*h0+PROBE_NM**2)/(2*PROBE_NM)
        if closed:
            raw=p0-KP*e[i]+integral
            p[i]=np.clip(raw,0,P_MAX)
            di=-KI*e[i]*dt
            # Conditional-integration anti-windup.
            if (0<=raw<=P_MAX) or (raw<0 and di>0) or (raw>P_MAX and di<0):
                integral+=di
        else: p[i]=p0
        if i+1<len(t):
            x[i+1]=z*x[i]+(1-z)*(COLD+s*temp[i]+eta*p[i])
    loss=10*np.log10(1+(x/(b*1e9*LAM**2/(2*C*1e9)))**2)
    return dict(t=t,temp=temp,x=x,p=p,e=e,loss=loss,p0=float(p0),b=b)

def settling_us(run, threshold=1):
    """Recovery in 6 <= t < 8 ms, in microseconds; None means censored.

    Zero means no threshold excursion. Recovery requires every remaining
    sample in the observation window to stay below the threshold.
    """
    ix=np.where((run['t']>=.006)&(run['t']<.008))[0]
    if len(ix)==0 or not np.all(np.isfinite(run['loss'][ix])):
        raise ValueError('Recovery requires a nonempty, finite observation window')
    bad=ix[run['loss'][ix]>threshold]
    if len(bad)==0:
        return 0.
    if bad[-1]==ix[-1]:
        return None
    return (run['t'][bad[-1]+1]-.006)*1e6

def main():
    peak=((B_GHZ-BI_GHZ)/B_GHZ)**2
    qloaded=F0/(B_GHZ*1e9)
    limit_nm=H_NM*np.sqrt(10**.1-1)
    df=np.linspace(-350,350,7001)
    cm=peak/(1+(2*df/B_GHZ)**2)
    exact,through,k=periodic(df)
    ds,ts,_=periodic(np.linspace(-FSR_GHZ/2,FSR_GHZ/2,20001))
    bmeasured=2*brentq(lambda f:periodic(f)[0]-.5*periodic(0)[0],.001,100)
    assert np.all(ds+ts<=1+1e-10) and np.min(ds+ts)>=0
    assert abs(bmeasured-B_GHZ)<1e-7
    assert np.isclose(drop_nm(H_NM),peak/2)
    assert FSR_GHZ>1600
    assert BI_GHZ<B_GHZ
    # Independent static control/noise check on timestep refinement.
    coarse=simulate(noise=0); fine=simulate(dt=DT/2,noise=0); finer=simulate(dt=DT/4,noise=0)
    check=np.max(np.abs(coarse['x']-fine['x'][::2]))
    check2=np.max(np.abs(fine['x']-finer['x'][::2]))
    bw=np.linspace(10,100,361)
    rejection=10*np.log10(1+(2*SPACING_GHZ/bw)**2)
    toler=bw*1e9*LAM**2/(2*C*1e9)*np.sqrt(10**.1-1)/S_NM_K
    loss_peak=-20*np.log10(1-BI_GHZ/bw)
    writecsv('bandwidth_tradeoff.csv',['bandwidth_GHz','adjacent_rejection_dB','temperature_tolerance_K','peak_loss_dB'],[bw,rejection,toler,loss_peak])
    writecsv('spectrum.csv',['detuning_GHz','drop_CMT','drop_periodic','through_periodic'],[df,cm,exact,through])
    fig,ax=plt.subplots(1,2,figsize=(10.3,3.7))
    ax[0].plot(df,10*np.log10(cm),color=BLUE,label='Coupled-mode model')
    ax[0].plot(df,10*np.log10(exact),'--',color=GOLD,label='Periodic ring model')
    for val in [-200,200]:ax[0].axvline(val,color='gray',ls=':',lw=1)
    ax[0].set(xlabel='Frequency detuning (GHz)',ylabel='Drop power / input power (dB)',ylim=(-30,1))
    ax[0].legend(fontsize=8,loc='lower center')
    ax[1].plot(bw,rejection,color=BLUE,label='Adjacent-channel rejection')
    ax[1].axhline(20,color='gray',ls='--');ax[1].axvline(30,color='gray',ls=':')
    ax[1].set(xlabel='Loaded bandwidth (GHz)',ylabel='Rejection (dB)',ylim=(10,34))
    a2=ax[1].twinx();a2.plot(bw,toler,color=RED);a2.set_ylabel('1-dB temperature tolerance (K)',color=RED)
    ax[1].text(33,29,'Selected: 30 GHz',fontsize=9)
    fig.tight_layout();savefig(fig,'01_spectrum_tradeoff')

    op=simulate(closed=False);cl=simulate();fail=simulate(failure=True)
    for name,r in [('open_loop',op),('closed_loop',cl),('saturation',fail)]:
        writecsv(name+'.csv',['time_s','ambient_delta_K','detuning_nm','heater_mW','estimated_detuning_nm','excess_loss_dB'],[r[a] for a in ['t','temp','x','p','e','loss']])
    fig,ax=plt.subplots(3,1,figsize=(9.7,7),sharex=True)
    ax[0].plot(cl['t']*1e3,cl['temp'],color=GOLD,label='Ambient temperature change')
    ax[0].set(ylabel='Temperature (K)');ax[0].legend(loc='upper left',fontsize=9)
    ax[1].plot(op['t']*1e3,op['x']*1e3,color=RED,label='Fixed heater')
    ax[1].plot(cl['t']*1e3,cl['x']*1e3,color=BLUE,label='Optical feedback')
    ax[1].axhspan(-limit_nm*1e3,limit_nm*1e3,color=BLUE,alpha=.09,label='1-dB detuning window')
    ax[1].set(ylabel='Detuning (pm)');ax[1].legend(loc='upper left',fontsize=8)
    ax[2].plot(op['t']*1e3,op['loss'],color=RED,label='Fixed heater')
    ax[2].plot(cl['t']*1e3,cl['loss'],color=BLUE,label='Optical feedback')
    ax[2].axhline(1,color='gray',ls='--');ax[2].set(xlabel='Time (ms)',ylabel='Excess loss (dB)')
    fig.tight_layout();savefig(fig,'02_control_response')

    fig,ax=plt.subplots(1,2,figsize=(10.3,3.6))
    mask=(cl['t']>=.0059)&(cl['t']<=.0066)
    ax[0].plot((cl['t'][mask]-.006)*1e6,cl['x'][mask]*1e3,color=BLUE,label='Residual detuning')
    ax[0].axhline(limit_nm*1e3,color='gray',ls='--',label='1-dB limit')
    ax[0].set(xlabel='Time from +2 K step (us)',ylabel='Residual detuning (pm)');ax[0].legend(fontsize=8)
    ax[1].plot(cl['t']*1e3,cl['p'],color=BLUE)
    ax[1].plot(cl['t']*1e3,(-COLD-S_NM_K*cl['temp'])/ETA,'--',color=GOLD,label='DC compensation requirement')
    ax[1].set(xlabel='Time (ms)',ylabel='Heater power (mW)');ax[1].legend(fontsize=8)
    fig.tight_layout();savefig(fig,'03_recovery_power')

    xx=np.linspace(-.6,.6,1601)
    ratio=2*PROBE_NM*xx/(H_NM**2+PROBE_NM**2+xx**2)
    fig,ax=plt.subplots(1,2,figsize=(10.3,3.6))
    ax[0].plot(xx*1000,ratio,color=BLUE)
    ax[0].axvspan(-limit_nm*1000,limit_nm*1000,color=BLUE,alpha=.08)
    ax[0].set(xlabel='Resonance detuning (pm)',ylabel='Normalized dual-pilot error')
    ax[1].plot(fail['t']*1e3,fail['x']*1e3,color=RED,label='Residual detuning')
    ax[1].axhline(400,color='gray',ls='--',label='Unavoidable DC error: 400 pm')
    ax[1].set(xlabel='Time (ms)',ylabel='Residual detuning (pm)')
    a2=ax[1].twinx();a2.plot(fail['t']*1e3,fail['p'],color=BLUE,alpha=.7);a2.set_ylabel('Heater power (mW)',color=BLUE)
    ax[1].legend(fontsize=8,loc='center right')
    fig.tight_layout();savefig(fig,'04_sensor_saturation')

    rng=np.random.default_rng(SEED+1); rows=[]
    for j in range(200):
        b=rng.uniform(24,36);s=rng.uniform(.04,.08);eta=rng.uniform(.08,.12)
        tau=rng.uniform(50e-6,200e-6);alpha=rng.uniform(1,6)
        r=simulate(SEED+100+j,b=b,s=s,eta=eta,tau=tau,alpha=alpha)
        m=r['t']>=.008
        rows.append([j,b,s,eta,tau*1e6,alpha,np.max(r['loss']),np.max(r['loss'][m]),settling_us(r),np.sqrt(np.mean(r['x'][m]**2))*1e3,np.mean(r['p'])])
    arr=np.asarray(rows)
    writecsv('sensitivity_200.csv',['trial','bandwidth_GHz','sensitivity_nm_K','heater_nm_mW','tau_us','loss_dB_cm','peak_excess_dB','late_peak_excess_dB','step_recovery_us','late_rms_pm','mean_power_mW'],arr.T)
    fig,ax=plt.subplots(1,2,figsize=(10.3,3.6))
    p=ax[0].scatter(arr[:,4],arr[:,6],c=arr[:,2]*1000,cmap='viridis',s=22,alpha=.85)
    fig.colorbar(p,ax=ax[0],label='Thermal sensitivity (pm/K)')
    ax[0].axhline(1,color='gray',ls='--');ax[0].set(xlabel='Thermal time constant (us)',ylabel='Peak transient excess loss (dB)')
    ax[1].hist(arr[:,8],bins=np.arange(-10,401,20),color=BLUE,edgecolor='white')
    ax[1].set(xlabel='Recovery to 1-dB window (us)',ylabel='Count of simulated parameter sets')
    fig.tight_layout();savefig(fig,'05_sensitivity')

    checks=dict(passivity=True,periodic_bandwidth_GHz=bmeasured,lorentz_half_power=True,
        timestep_max_difference_pm=check*1e3,timestep_5_to_2p5us_max_difference_pm=check2*1e3,
        noiseless_peak_loss_dB_by_dt=[float(max(r['loss'])) for r in [coarse,fine,finer]],fsr_exceeds_grid_span=True,
        cmt_periodic_max_abs_dB_within_200GHz=float(np.max(np.abs(10*np.log10(cm[np.abs(df)<=200]/exact[np.abs(df)<=200])))))
    metrics=dict(grid_center_nm=LAM,fsr_GHz=FSR_GHZ,intrinsic_linewidth_GHz=BI_GHZ,
        loaded_Q=qloaded,intrinsic_Q=F0/(BI_GHZ*1e9),coupler_power_fraction=k,
        peak_drop=peak,peak_insertion_loss_dB=-10*np.log10(peak),
        adjacent_rejection_dB=float(10*np.log10(1+(400/B_GHZ)**2)),
        periodic_adjacent_rejection_dB=float(10*np.log10(periodic(0)[0]/periodic(200)[0])),
        total_7_channel_crosstalk_dB=float(10*np.log10(sum(1/(1+(2*SPACING_GHZ*j/B_GHZ)**2) for j in [-3,-2,-1,1,2,3,4]))),
        periodic_total_7_channel_crosstalk_dB=float(10*np.log10(sum(periodic(SPACING_GHZ*j)[0]/periodic(0)[0] for j in [-3,-2,-1,1,2,3,4]))),
        one_dB_detuning_pm=limit_nm*1000,one_dB_temp_K=limit_nm/S_NM_K,
        equivalent_full_width_pm=H_NM*2000,ten_K_excess_dB=float(10*np.log10(1+(.6/H_NM)**2)),
        open_loop_max_excess_dB=float(max(op['loss'])),closed_loop_max_excess_dB=float(max(cl['loss'])),
        closed_late_rms_pm=float(np.sqrt(np.mean(cl['x'][cl['t']>=.008]**2))*1000),
        closed_late_peak_excess_dB=float(max(cl['loss'][cl['t']>=.008])),
        step_recovery_us=settling_us(cl),step_recovery_to_0p1dB_us=settling_us(cl,.1),mean_heater_mW=float(np.mean(cl['p'])),
        min_heater_mW=float(min(cl['p'])),max_heater_mW=float(max(cl['p'])),
        max_hot_delta_K=-COLD/S_NM_K,max_cold_delta_K=(-COLD-ETA*P_MAX)/S_NM_K,
        scan_dwell_min_ms=81*5*TAU*1e3,saturation_final_pm=float(fail['x'][-1]*1000),
        saturation_final_loss_dB=float(fail['loss'][-1]),
        sensitivity_trials=200,sensitivity_late_all_within_1dB=bool(np.all(arr[:,7]<1)),
        sensitivity_late_worst_excess_dB=float(max(arr[:,7])),sensitivity_peak_worst_excess_dB=float(max(arr[:,6])),
        sensitivity_recovery_worst_us=float(max(arr[:,8])),sensitivity_recovery_median_us=float(np.median(arr[:,8])),
        sensitivity_late_rms_worst_pm=float(max(arr[:,9])),
        sideband_16GHz_excess_dB=float(10*np.log10(1+(32/B_GHZ)**2)))
    env=dict(python=sys.version,numpy=np.__version__,scipy=scipy.__version__,matplotlib=matplotlib.__version__,platform=platform.platform(),seed=SEED)
    parameters=dict(center_frequency_Hz=F0,group_index=NG,radius_um=R_UM,propagation_loss_dB_cm=ALPHA_DB_CM,
        bandwidth_GHz=B_GHZ,spacing_GHz=SPACING_GHZ,heater_efficiency_nm_mW=ETA,thermal_sensitivity_nm_K=S_NM_K,
        time_constant_s=TAU,power_max_mW=P_MAX,cold_detuning_nm=COLD,Kp_mW_nm=KP,Ki_mW_nm_s=KI,
        sample_period_s=DT,probe_offset_nm=PROBE_NM,normalized_power_noise_std=NOISE)
    for name,obj in [('metrics',metrics),('checks',checks),('environment',env),('parameters',parameters)]:
        (DATA/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'metrics':metrics,'checks':checks,'environment':env},indent=2))

if __name__=='__main__': main()
