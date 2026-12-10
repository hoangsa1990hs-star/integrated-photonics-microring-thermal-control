"""Independent audit: saved data, transfer amplitudes, state equations and metrics.

Does not import the project's simulation or plotting modules.
Run from the project root: py -X utf8 audits/reliability-20261209/audit_numeric.py
"""
from pathlib import Path
import csv
import json
import hashlib
import numpy as np
from scipy.optimize import brentq, lsq_linear

AUDIT = Path(__file__).resolve().parent
ROOT = AUDIT.parents[1]
DATA = ROOT / "data"
MET = json.loads((DATA / "metrics.json").read_text(encoding="utf8"))
INN = json.loads((DATA / "innovation_metrics.json").read_text(encoding="utf8"))
PAR = json.loads((DATA / "parameters.json").read_text(encoding="utf8"))
METHODS = ["independent", "boosted", "decoupled", "constrained"]

def read(name):
    return np.genfromtxt(DATA/name, delimiter=",", names=True)

def check_close(actual, expected, tolerance=1e-9):
    err = float(np.max(np.abs(np.asarray(actual)-np.asarray(expected))))
    if err > tolerance:
        raise AssertionError((err, tolerance))
    return err

def main(skip_rerun=False):
    report = {}
    # Reproducibility checks compare all data, not PDF creation metadata.
    reruns = []
    if not skip_rerun:
        for original in sorted(DATA.iterdir()):
            recreated = AUDIT / "rerun/data" / original.name
            if original.name == "environment.json":
                a=json.loads(original.read_text(encoding="utf8"));b=json.loads(recreated.read_text(encoding="utf8"))
                reruns.append(dict(file=original.name, same_scientific_environment=
                    all(a[k]==b[k] for k in ["python","numpy","scipy","matplotlib","seed"])))
            else:
                same=original.read_bytes()==recreated.read_bytes()
                if not same:
                    # JSON number values are an additional check if serialization changed.
                    if original.suffix==".json":
                        assert json.loads(original.read_text(encoding="utf8"))==json.loads(recreated.read_text(encoding="utf8")),original.name
                    else:
                        raise AssertionError("Rerun differs: "+original.name)
                reruns.append(dict(file=original.name, byte_identical=same))
    report["rerun"]=reruns
    report["rerun_comparison_skipped"]=skip_rerun

    # Independent complex-amplitude formulation of a symmetric add/drop ring.
    c=299792458.
    lam=c/230.6e12*1e9
    circumference=2*np.pi*5e-6
    fsr=c/(4.2*circumference)/1e9
    a=10**(-3*circumference*100/20)
    def transfer(f,k):
        t=np.sqrt(1-k)
        phase=np.exp(-2j*np.pi*np.asarray(f)/fsr)
        denom=1-a*t*t*phase
        drop=np.abs(k*np.sqrt(a)*np.sqrt(phase)/denom)**2
        through=np.abs(t*(1-a*phase)/denom)**2
        return drop,through
    k30=brentq(lambda k:transfer(15,k)[0]/transfer(0,k)[0]-.5,.001,.2,xtol=1e-14)
    kcas=brentq(lambda k:(transfer(15,k)[0]/transfer(0,k)[0])**2-.5,.001,.2,xtol=1e-14)
    bcas=2*brentq(lambda f:transfer(f,kcas)[0]/transfer(0,kcas)[0]-.5,0,100)
    channels=np.array([-3,-2,-1,1,2,3,4])*200
    leak1=10*np.log10(np.sum(transfer(channels,k30)[0]/transfer(0,k30)[0]))
    leak2=10*np.log10(np.sum((transfer(channels,kcas)[0]/transfer(0,kcas)[0])**2))
    full=np.linspace(-fsr/2,fsr/2,40001)
    d,th=transfer(full,k30)
    assert min(d)>=0 and min(th)>=0 and np.max(d+th)<=1+1e-12
    h=30e9*(lam*1e-9)**2/(2*c)*1e9
    bi=(c/4.2)*(3*100*np.log(10)/10)/(2*np.pi)/1e9
    peakloss=-20*np.log10(1-bi/30)
    optics=dict(center_wavelength_nm=lam,fsr_GHz=fsr,
        coupler_power_fraction=k30,single_peak_loss_dB=peakloss,
        single_leakage_dB=leak1,dual_leakage_dB=leak2,
        per_ring_bandwidth_GHz=bcas,
        composite_bandwidth_GHz=2*brentq(lambda f:(transfer(f,kcas)[0]/transfer(0,kcas)[0])**2-.5,0,100),
        peak_loss_with_assumed_routing_dB=-20*np.log10(transfer(0,kcas)[0])+.2-20*np.log10(.99),
        one_dB_detuning_pm=h*np.sqrt(10**.1-1)*1000,
        one_dB_temperature_tolerance_K=h*np.sqrt(10**.1-1)/.06,
        passivity_max_sum=float(np.max(d+th)))
    check_close(lam,MET["grid_center_nm"])
    check_close(fsr,MET["fsr_GHz"])
    check_close(leak1,MET["periodic_total_7_channel_crosstalk_dB"])
    check_close(leak2,INN["structures"][2]["total_crosstalk_dB"])
    check_close(bcas,INN["per_ring_bandwidth_GHz"])
    check_close(optics["peak_loss_with_assumed_routing_dB"],INN["cascade_peak_including_route_monitor_dB"])
    spectrum=read("spectrum.csv")
    report["spectrum_max_difference"]=dict(
        drop=check_close(transfer(spectrum["detuning_GHz"],k30)[0],spectrum["drop_periodic"]),
        through=check_close(transfer(spectrum["detuning_GHz"],k30)[1],spectrum["through_periodic"]))
    report["independent_optics"]=optics

    # Independently check each state transition, saved loss and controller output.
    single={}
    for name in ["open_loop","closed_loop","saturation"]:
        v=read(name+".csv")
        x=v["detuning_nm"];p=v["heater_mW"];e=v["estimated_detuning_nm"]
        z=np.exp(-np.diff(v["time_s"])/.0001)
        pred=z*x[:-1]+(1-z)*(-.8+.06*v["ambient_delta_K"][:-1]+.1*p[:-1])
        loss=10*np.log10(1+(x/h)**2)
        integral=0.;power=[]
        for est in e:
            raw=8-20*est+integral
            command=np.clip(raw,0,20) if name!="open_loop" else 8
            power.append(command)
            delta=-2e5*est*1e-5
            if 0<=raw<=20 or raw<0 and delta>0 or raw>20 and delta<0:
                integral+=delta
        w=(v["time_s"]>=.006)&(v["time_s"]<.008)
        bad=np.flatnonzero(w&(loss>1))
        indices=np.flatnonzero(w)
        censored=bool(len(bad) and bad[-1]==indices[-1])
        recovery=0 if not len(bad) else None if censored else float((v["time_s"][bad[-1]+1]-.006)*1e6)
        single[name]=dict(state_max_error_nm=check_close(pred,x[1:]),
            loss_max_error_dB=check_close(loss,v["excess_loss_dB"]),
            controller_max_error_mW=check_close(power,p),
            peak_loss_dB=float(max(loss)),recovery_to_1dB_us=recovery,
            recovery_censored_at_2ms=censored,
            final_detuning_pm=float(x[-1]*1000))
    report["single_ring"]=single

    g=np.array(INN["actual_G_nm_mW"]);ghat=np.array(INN["calibrated_G_nm_mW"])
    dual={}; endpoint=[]
    hh=bcas*1e9*(lam*1e-9)**2/(2*c)*1e9
    for method in METHODS:
        v=read("cascade_"+method+".csv")
        t=v["time_s"];x=np.c_[v["detuning1_nm"],v["detuning2_nm"]]
        p=np.c_[v["power1_mW"],v["power2_mW"]]
        e=np.c_[v["estimate1_nm"],v["estimate2_nm"]]
        temp=np.c_[v["temperature1_K"],v["temperature2_K"]]
        pred=np.exp(-.1)*x[:-1]+(1-np.exp(-.1))*(-.8+.06*temp[:-1]+p[:-1]@g.T)
        loss=np.sum(10*np.log10(1+(x/hh)**2),axis=1)
        p0=np.linalg.solve(g,[.8,.8]);m=np.eye(2)
        if method in ["decoupled","constrained"]:
            m=.1*np.linalg.inv(ghat)
        elif method=="boosted":
            rhohat=.5*(ghat[0,1]/ghat[0,0]+ghat[1,0]/ghat[1,1])
            m/=1-rhohat
        integ=np.zeros(2);calculated=[]
        for est in e:
            u=-20*est+integ;raw=p0+m@u
            if method=="constrained":
                command=lsq_linear(ghat,ghat@p0+.1*u,bounds=(0,20),tol=1e-13).x
            else:
                command=np.clip(raw,0,20)
            calculated.append(command)
            integ+=-2e5*1e-5*est+.1*np.linalg.solve(m,command-raw)
        window=(t>=.004)&(t<.006);full_window=(t>=.004)&(t<=.006)
        norm=np.sum(np.abs(x),axis=1)*1000
        iae=float(np.trapezoid(norm[window],t[window]*1000))
        iae_full=float(np.trapezoid(norm[full_window],t[full_window]*1000))
        late=t>=.006
        bad=np.flatnonzero(window&(loss>.1))
        recovery=0 if len(bad)==0 else (t[bad[-1]+1]-.004)*1e6
        met=INN["nominal"][method]
        dual[method]=dict(state_max_error_nm=check_close(pred,x[1:]),
            loss_max_error_dB=check_close(loss,v["cascade_excess_loss_dB"]),
            controller_max_error_mW=check_close(calculated,p),
            IAE_pm_ms=iae,IAE_full_closed_interval_pm_ms=iae_full,
            full_interval_change_percent=100*(iae_full/iae-1),
            recovery_us=float(recovery),ripple_mW=float(np.sqrt(np.mean(np.var(p[late],axis=0)))),
            rms_detuning_pm=float(np.sqrt(np.mean(x[late]**2))*1000))
        check_close(iae,met["differential_IAE_pm_ms"])
        check_close(recovery,met["recovery_to_0p1dB_us"])
        check_close(dual[method]["ripple_mW"],met["power_ripple_std_mW"])
        check_close(dual[method]["rms_detuning_pm"],met["late_rms_pm"])
        # Explicitly quantify the integral endpoint omission under stress.
        s=read("cascade_unreachable_"+method+".csv")
        tx=s["time_s"];value=(np.abs(s["detuning1_nm"])+np.abs(s["detuning2_nm"]))*1000
        w0=(tx>=.004)&(tx<.006);w1=(tx>=.004)&(tx<=.006)
        v0=float(np.trapezoid(value[w0],tx[w0]*1000));v1=float(np.trapezoid(value[w1],tx[w1]*1000))
        endpoint.append(dict(method=method,reported_IAE=v0,full_interval_IAE=v1,change_percent=100*(v1/v0-1)))
    report["dual_ring"]=dual
    report["IAE_endpoint_omission_stress"]=endpoint
    report["nominal_reduction_percent"]=100*(1-dual["constrained"]["IAE_pm_ms"]/dual["independent"]["IAE_pm_ms"])
    report["nominal_reduction_full_interval_percent"]=100*(1-dual["constrained"]["IAE_full_closed_interval_pm_ms"]/dual["independent"]["IAE_full_closed_interval_pm_ms"])
    report["calibration_relative_error"]=float(np.linalg.norm(ghat-g)/np.linalg.norm(g))

    with (DATA/"cascade_paired_100.csv").open(encoding="utf8") as f:rows=list(csv.DictReader(f))
    trials={}
    for row in rows:
        trial=int(row["trial"]);trials.setdefault(trial,{})[row["method"]]=row
        for k,v in row.items():
            if k!="method":assert np.isfinite(float(v)),(k,v)
    assert len(rows)==400 and len(trials)==100
    for trial,series in trials.items():
        assert set(series)==set(METHODS)
        keys=list(series["independent"])[:16]
        for method in METHODS:
            for k in keys:
                if k!="method":assert series[method][k]==series["independent"][k]
    ratios=[float(s["constrained"]["IAE_pm_ms"])/float(s["independent"]["IAE_pm_ms"]) for s in trials.values()]
    report["paired_summary"]=dict(rows=len(rows),paired_trials=len(trials),
        improved=int(np.sum(np.array(ratios)<1)),not_improved=int(np.sum(np.array(ratios)>=1)),
        median_ratio=float(np.median(ratios)),ratio_range=[min(ratios),max(ratios)],
        max_peak_by_method={m:max(float(s[m]["peak_dB"]) for s in trials.values()) for m in METHODS})
    sens=read("sensitivity_200.csv")
    report["single_sensitivity"]=dict(samples=len(sens),
        worst_peak_dB=float(max(sens["peak_excess_dB"])),
        worst_recovery_us=float(max(sens["step_recovery_us"])),
        worst_late_peak_dB=float(max(sens["late_peak_excess_dB"])))
    check_close(report["single_sensitivity"]["worst_peak_dB"],MET["sensitivity_peak_worst_excess_dB"])
    check_close(report["single_sensitivity"]["worst_recovery_us"],MET["sensitivity_recovery_worst_us"])
    check_close(report["paired_summary"]["improved"],INN["box_beats_independent_IAE_count"])
    # Independent static actuator feasibility.
    stress_g=np.array([[.1,.08],[.08,.1]])
    demand=np.array([.8,.8])-.06*np.array([4,0])
    required=np.linalg.solve(stress_g,demand)
    optimum=lsq_linear(stress_g,demand,bounds=(0,20),tol=1e-14)
    report["static_stress"]=dict(required_power_mW=required.tolist(),
        constrained_least_squares_mW=optimum.x.tolist(),
        constrained_rms_residual_pm=float(np.sqrt(np.mean((stress_g@optimum.x-demand)**2))*1000))
    protected=json.loads((AUDIT/"original_hashes.json").read_text(encoding="utf8"))
    prior_pdf_hash=protected.pop("main.pdf",None)
    for f,expected in protected.items():
        assert hashlib.sha256((ROOT/f).read_bytes()).hexdigest()==expected,f
    report["original_scientific_files_unchanged"]=len(protected)
    if prior_pdf_hash:
        report["manuscript_pdf"]=dict(
            pre_appendix_sha256=prior_pdf_hash,
            current_sha256=hashlib.sha256((ROOT/"main.pdf").read_bytes()).hexdigest(),
            updated_to_include_code_appendix=
                prior_pdf_hash!=hashlib.sha256((ROOT/"main.pdf").read_bytes()).hexdigest(),
        )
    (AUDIT/"numeric_checks.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-rerun",action="store_true",help="Skip duplicate rerun comparison; keep every independent physics check")
    main(skip_rerun=parser.parse_args().skip_rerun)
