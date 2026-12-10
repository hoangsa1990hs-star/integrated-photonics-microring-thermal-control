"""Redraw the nine paper figures from saved CSV/JSON, without rerunning models.

Run AFTER simulate.py and innovation.py to restore the paper figure styling.
Original simulation data and model code are read-only. A separately recorded
analytic sensor curve uses the published equation and data/parameters.json.
"""
from pathlib import Path
import csv
import json
import hashlib
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator, LogLocator
from matplotlib.offsetbox import TextArea, HPacker, AnchoredOffsetbox

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; FIG=ROOT/'figures'; AUX=ROOT/'figure_data'
AUX.mkdir(exist_ok=True)
FONT=next((f for f in ['Microsoft YaHei','Noto Sans CJK SC','Noto Sans SC','SimHei','Noto Sans CJK JP','Noto Sans CJK TC']
           if any(x.name==f for x in fm.fontManager.ttflist)),None)
if FONT is None:
    raise RuntimeError('Install a CJK font: Microsoft YaHei or the Noto Sans CJK family.')
plt.rcParams.update({
    'font.family':FONT,'font.size':8.5,'axes.titlesize':9,'axes.labelsize':8.5,
    'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,
    'axes.unicode_minus':False,'axes.spines.top':True,'axes.spines.right':True,
    'axes.edgecolor':'#333333','axes.linewidth':.65,'text.color':'#222222',
    'axes.labelcolor':'#222222','xtick.color':'#333333','ytick.color':'#333333',
    'xtick.major.size':3,'ytick.major.size':3,'xtick.major.width':.6,'ytick.major.width':.6,
    'axes.grid':False,'lines.linewidth':1.2,'pdf.fonttype':42,'ps.fonttype':42,
    'svg.fonttype':'none','savefig.dpi':320,'figure.dpi':140,
    'figure.facecolor':'white','axes.facecolor':'white','legend.frameon':False,
    'mathtext.fontset':'dejavusans','figure.constrained_layout.h_pad':.045,
    'figure.constrained_layout.w_pad':.045,
})
# Selected academic-figure preset, inlined for a self-contained submission.
# Original fills follow the reference swatch HEX labels, not sampled JPEG pixels.
PRESET='materials-pastel'
PALETTE=dict(coral='#FCAFA8',apricot='#FCD5AA',mint='#ADD8CE',
             blue='#B0D2EE',pink='#F4C8D9',lavender='#CDC4E3')

def contrast_ratio(color):
    rgb=[int(color[i:i+2],16)/255 for i in (1,3,5)]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return 1.05/(sum(v*w for v,w in zip(linear,(.2126,.7152,.0722)))+.05)

def stroke_color(fill,min_contrast=3):
    """reference_style.py algorithm: mix toward #202020 until target white contrast."""
    rgb=[int(fill[i:i+2],16)/255 for i in (1,3,5)]
    for step in range(101):
        amount=step/100
        color='#'+''.join(f'{round(((1-amount)*v+amount*32/255)*255):02X}' for v in rgb)
        if contrast_ratio(color)>=min_contrast: return color
    return '#202020'

STROKES={name:stroke_color(fill) for name,fill in PALETTE.items()}
BLUE=STROKES['blue']; RED=STROKES['coral']; GOLD=STROKES['apricot']
PURPLE=STROKES['lavender']; GRAY='#7B8186'
BLUE_TEXT=stroke_color(PALETTE['blue'],4.5); RED_TEXT=stroke_color(PALETTE['coral'],4.5)
METHODS=['independent','boosted','decoupled','constrained']
LABELS=['独立 PI','提高增益 PI','矩阵 PI＋截断','矩阵 PI＋受限分配']
COLORS=[RED,GOLD,PURPLE,BLUE]
FILLS=[PALETTE[k] for k in ['coral','apricot','lavender','blue']]
STYLES=['--','-.',':','-']
MARKERS=['o','s','^','D']
MET=json.loads((DATA/'metrics.json').read_text(encoding='utf8'))
INN=json.loads((DATA/'innovation_metrics.json').read_text(encoding='utf8'))
PAR=json.loads((DATA/'parameters.json').read_text(encoding='utf8'))
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA.iterdir() if p.is_file()}
checks=[]

def read(name):
    return np.genfromtxt(DATA/name,delimiter=',',names=True,encoding='utf8')

def mixed(name):
    with (DATA/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def canvas(rows=1,cols=2,height=2.65,**kw):
    fig,axes=plt.subplots(rows,cols,figsize=(6.4,height),layout='constrained',**kw)
    for ax in np.asarray(axes).flat:
        ax.set_axisbelow(True)
        ax.grid(False)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        ax.margins(x=0)
    return fig,axes

def panel(ax,letter,title):
    ax.set_title(' ',loc='left',pad=9,fontsize=12)
    label=TextArea(f'({letter})',textprops={'fontsize':12,'fontweight':'bold','fontfamily':'DejaVu Sans'})
    words=TextArea(title,textprops={'fontsize':9,'fontfamily':FONT})
    box=HPacker(children=[label,words],align='center',pad=0,sep=5)
    artist=AnchoredOffsetbox(loc='lower left',child=box,pad=0,borderpad=0,
                            bbox_to_anchor=(0,1.035),bbox_transform=ax.transAxes,frameon=False)
    ax.add_artist(artist)

def note(ax,s,xy=(.98,.94),ha='right',color='#46515B'):
    return ax.text(*xy,s,transform=ax.transAxes,ha=ha,va='top',fontsize=8,color=color,
                   bbox=dict(facecolor='white',edgecolor='none',alpha=.88,pad=1.5))

def guide(ax,y,label=None):
    ax.axhline(y,color='#8B969E',lw=.85,ls=(0,(4,3)),zorder=1)
    if label: ax.text(.99,y,label,transform=ax.get_yaxis_transform(),ha='right',va='bottom',fontsize=7.8,color='#6C7680')

def legend(fig,handles,labels,ncol=2):
    fig.legend(handles,labels,loc='outside upper center',ncol=ncol,
               handlelength=2.5,columnspacing=1.8,borderpad=.35)

def method_legend(fig):
    legend(fig,[Line2D([],[],color=c,ls=s,lw=1.2,marker=m,ms=3.4,
                      markerfacecolor=f,markeredgewidth=.65)
                for c,f,s,m in zip(COLORS,FILLS,STYLES,MARKERS)],LABELS)

def method_line(ax,i,x,y,*,dense=False):
    marks=(i*max(1,len(x)//32),max(1,len(x)//8)) if len(x)>=20 else (i%2,2)
    ax.plot(x,y,color=COLORS[i],ls=STYLES[i],lw=.8 if dense else 1.2,
            marker=None if dense else MARKERS[i],ms=3.2,markerfacecolor=FILLS[i],
            markeredgewidth=.65,markevery=marks,alpha=1)

def save(fig,name,sources):
    fig.canvas.draw()
    for ext in ['pdf','svg','png']:
        fig.savefig(FIG/f'{name}.{ext}',dpi=320)
    tree=ET.parse(FIG/f'{name}.svg')
    ntext=len(tree.findall('.//{http://www.w3.org/2000/svg}text'))
    assert ntext>0, name
    checks.append({'figure':name,'sources':sources,'svg_text_nodes':ntext,
                   'size_inches':list(fig.get_size_inches()),'png_dpi':320})
    plt.close(fig)

def main():
    spec=read('spectrum.csv'); trade=read('bandwidth_tradeoff.csv')
    fig,ax=canvas(height=2.8)
    a=ax[0]
    h1,=a.plot(spec['detuning_GHz'],10*np.log10(spec['drop_CMT']),color=BLUE,label='耦合模模型')
    h2,=a.plot(spec['detuning_GHz'],10*np.log10(spec['drop_periodic']),ls='--',color=GOLD,label='周期模型')
    for val in [-200,200]: a.axvline(val,color='#9DA7AF',ls=':',lw=.8)
    a.set(xlim=(-350,350),ylim=(-30,1),xlabel='频率失谐（GHz）',ylabel='下载功率 / 输入功率（dB）')
    a.set_xticks([-300,-150,0,150,300]);panel(a,'a','共振光谱与相邻载频')
    a=ax[1];a.plot(trade['bandwidth_GHz'],trade['adjacent_rejection_dB'],color=BLUE)
    a.set(xlim=(0,100),ylim=(0,36),xlabel='加载带宽（GHz）',ylabel='单邻道抑制比（dB）')
    a.yaxis.label.set_color(BLUE_TEXT);a.tick_params(axis='y',colors=BLUE_TEXT)
    a.axvline(30,color='#939DA5',ls=':',lw=.9);guide(a,20)
    b=a.twinx();b.plot(trade['bandwidth_GHz'],trade['temperature_tolerance_K'],ls='--',color=RED)
    b.set(ylim=(0,2.6),ylabel='1 dB 温度容差（K）');b.yaxis.label.set_color(RED_TEXT);b.tick_params(axis='y',colors=RED_TEXT)
    b.spines['right'].set_visible(True);b.spines['right'].set_color(RED);b.yaxis.set_major_locator(MaxNLocator(4))
    note(a,'选取 30 GHz',(.49,.92),ha='center');panel(a,'b','带宽与温度容差的取舍')
    legend(fig,[h1,h2],['耦合模模型','周期模型'])
    save(fig,'01_spectrum_tradeoff',['data/spectrum.csv','data/bandwidth_tradeoff.csv'])

    op=read('open_loop.csv');cl=read('closed_loop.csv');fail=read('saturation.csv')
    t=cl['time_s']*1e3;lim=MET['one_dB_detuning_pm']
    fig,ax=canvas(3,1,4.75,sharex=True)
    ax[0].plot(t,cl['ambient_delta_K'],color=GOLD)
    ax[0].set(ylim=(-.15,7),ylabel='温度变化（K）');panel(ax[0],'a','合成环境温度输入')
    for a in ax:
        a.set_xlim(0,12);a.set_xticks([0,2,4,6,8,10,12])
        a.axvline(6,color='#B9C1C7',ls=':',lw=.8)
    for key,mult,a in [('detuning_nm',1000,ax[1]),('excess_loss_dB',1,ax[2])]:
        a.plot(t,op[key]*mult,color=RED,ls='--')
        a.plot(t,cl[key]*mult,color=BLUE)
    ax[1].axhspan(-lim,lim,color=PALETTE['blue'],alpha=.30,zorder=0)
    ax[1].set(ylim=(-60,410),ylabel='谐振失谐（pm）');panel(ax[1],'b','固定加热与光学反馈')
    note(ax[1],'浅蓝区域：1 dB 容限',(.02,.88),ha='left')
    guide(ax[2],1,'1 dB 阈值');ax[2].set(ylim=(-.4,14.6),xlabel='时间（ms）',ylabel='附加损耗（dB）')
    panel(ax[2],'c','相对对准峰值的附加损耗')
    note(ax[2],f'峰值：固定 {MET["open_loop_max_excess_dB"]:.3f} dB\n反馈 {MET["closed_loop_max_excess_dB"]:.3f} dB',(.02,.95),ha='left')
    legend(fig,[Line2D([],[],color=RED,ls='--'),Line2D([],[],color=BLUE)],['固定加热','光学反馈'])
    save(fig,'02_control_response',['data/open_loop.csv','data/closed_loop.csv','data/metrics.json'])

    fig,ax=canvas(height=2.65)
    q=(cl['time_s']>=.0059)&(cl['time_s']<=.0066)
    ax[0].plot((cl['time_s'][q]-.006)*1e6,cl['detuning_nm'][q]*1e3,color=BLUE)
    guide(ax[0],lim,'1 dB 边界')
    ax[0].set(xlim=(-100,600),ylim=(-2,50),xlabel='相对 2 K 阶跃的时间（μs）',ylabel='残余失谐（pm）')
    panel(ax[0],'a','局部阶跃响应')
    p0=ax[1].plot(t,cl['heater_mW'],color=BLUE)[0]
    p1=ax[1].plot(t,(-PAR['cold_detuning_nm']-PAR['thermal_sensitivity_nm_K']*cl['ambient_delta_K'])/PAR['heater_efficiency_nm_mW'],color=GOLD,ls='--')[0]
    ax[1].set(xlim=(0,12),ylim=(0,9),xlabel='时间（ms）',ylabel='加热功率（mW）');panel(ax[1],'b','反馈功率与静态补偿需求')
    legend(fig,[p0,p1],['闭环输出','理想静态需求'])
    save(fig,'03_recovery_power',['data/closed_loop.csv','data/parameters.json','data/metrics.json'])

    xx=np.linspace(-.6,.6,1601);d=PAR['probe_offset_nm'];h=MET['equivalent_full_width_pm']/2000
    err=2*d*xx/(h*h+d*d+xx*xx)
    np.savetxt(AUX/'dual_probe_response.csv',np.column_stack([xx*1000,err]),delimiter=',',
               header='detuning_pm,normalized_error',comments='')
    fig,ax=canvas(height=2.8)
    ax[0].plot(xx*1e3,err,color=BLUE);ax[0].axhline(0,color='#CCD2D7',lw=.6)
    ax[0].axvspan(-lim,lim,color=PALETTE['blue'],alpha=.30)
    ax[0].set(xlim=(-600,600),ylim=(-.5,.5),xlabel='谐振失谐（pm）',ylabel='归一化双探针误差')
    ax[0].set_xticks([-600,-300,0,300,600]);panel(ax[0],'a','探针读出的非线性')
    a=ax[1];p0,=a.plot(fail['time_s']*1e3,fail['detuning_nm']*1e3,color=RED)
    guide(a,400,'稳态残差 400 pm')
    a.set(xlim=(0,12),ylim=(0,1300),xlabel='时间（ms）',ylabel='残余失谐（pm）')
    b=a.twinx();p1,=b.plot(fail['time_s']*1e3,fail['heater_mW'],color=BLUE,ls='--')
    b.set(ylim=(-.2,9),ylabel='加热功率（mW）');b.tick_params(axis='y',colors=BLUE_TEXT);b.yaxis.label.set_color(BLUE_TEXT)
    b.spines['right'].set_visible(True);b.spines['right'].set_color(BLUE);b.yaxis.set_major_locator(MaxNLocator(4))
    panel(a,'b','20 K 温升下的加热饱和')
    legend(fig,[p0,p1],['残余失谐','加热功率'])
    save(fig,'04_sensor_saturation',['data/saturation.csv','data/parameters.json','data/metrics.json','figure_data/dual_probe_response.csv'])

    sens=read('sensitivity_200.csv')
    fig,ax=canvas(height=2.7)
    # Independent monotonic lightness map for a continuous physical quantity.
    cmap=LinearSegmentedColormap.from_list('thermal_blue',['#E5EFF6','#99B9D3','#405D79'])
    sc=ax[0].scatter(sens['tau_us'],sens['peak_excess_dB'],c=sens['sensitivity_nm_K']*1000,
                     cmap=cmap,vmin=40,vmax=80,s=13,linewidths=.25,edgecolors='#637889')
    cb=fig.colorbar(sc,ax=ax[0],pad=.025,fraction=.055,aspect=24)
    cb.set_label('热灵敏度（pm/K）',fontsize=8);cb.ax.tick_params(labelsize=7.5);cb.outline.set_linewidth(.4)
    guide(ax[0],1)
    ax[0].set(xlim=(0,210),ylim=(0,1.8),xlabel='热时间常数（μs）',ylabel='瞬态峰值损耗（dB）')
    panel(ax[0],'a','200 组参数的瞬态响应')
    ax[1].hist(sens['step_recovery_us'],bins=np.arange(0,201,20),color=PALETTE['blue'],edgecolor=BLUE,linewidth=.6)
    ax[1].set(xlim=(0,200),ylim=(0,180),xlabel='恢复至 1 dB 窗口的时间（μs）',ylabel='样本数')
    panel(ax[1],'b','恢复时间分布')
    note(ax[1],'0：未离开 1 dB 窗口\n全部 200 组样本',(.98,.94))
    assert len(sens)==200
    save(fig,'05_sensitivity',['data/sensitivity_200.csv'])

    spec=read('cascade_spectra.csv');fig,ax=canvas(height=2.75)
    handles=[]
    for key,c,ls in [('single_30GHz',RED,'--'),('cascade_30GHz_per_ring',GOLD,':'),('cascade_equal_bandwidth',BLUE,'-')]:
        y=spec[key];handles.append(ax[0].plot(spec['detuning_GHz'],10*np.log10(y),color=c,ls=ls)[0])
        ax[1].plot(spec['detuning_GHz'],10*np.log10(y/y.max()),color=c,ls=ls)
    ax[0].set(xlim=(-400,400),ylim=(-60,1),xlabel='频率失谐（GHz）',ylabel='内部功率传输（dB）')
    ax[0].set_xticks([-400,-200,0,200,400]);panel(ax[0],'a','级联结构的带外抑制')
    ax[1].set(xlim=(-35,35),ylim=(-10,1),xlabel='频率失谐（GHz）',ylabel='相对峰值传输（dB）')
    ax[1].set_xticks([-30,-15,0,15,30]);guide(ax[1],-10*np.log10(2))
    ax[1].annotate('',xy=(15,-3.0103),xytext=(-15,-3.0103),arrowprops={'arrowstyle':'<->','color':'#46515B','lw':.8})
    ax[1].text(0,-4.0,'组合带宽 30 GHz',ha='center',va='top',fontsize=8)
    panel(ax[1],'b','通带局部放大')
    legend(fig,handles,['单环 30 GHz','直接级联','等带宽级联'],3)
    save(fig,'06_equal_bandwidth_cascade',['data/cascade_spectra.csv'])

    nominal={m:read(f'cascade_{m}.csv') for m in METHODS}
    fig,ax=canvas(2,2,4.8)
    for i,m in enumerate(METHODS):
        v=nominal[m];q=(v['time_s']>=.0039)&(v['time_s']<=.0049);tt=(v['time_s'][q]-.004)*1e6
        method_line(ax[0,0],i,tt,v['cascade_excess_loss_dB'][q])
        method_line(ax[0,1],i,tt,(v['detuning1_nm'][q]-v['detuning2_nm'][q])*500)
        z=v['time_s']>=.006
        method_line(ax[1,0],i,(v['time_s'][z]-.006)*1e3,v['power1_mW'][z]-v['power1_mW'][z].mean(),dense=True)
    ax[0,0].set(xlim=(-100,900),ylim=(-.04,1.5),xlabel='相对局部阶跃的时间（μs）',ylabel='双环附加损耗（dB）')
    panel(ax[0,0],'a','局部扰动的光损耗')
    ax[0,1].set(xlim=(-100,900),ylim=(-1,62),xlabel='相对局部阶跃的时间（μs）',ylabel='差模失谐（pm）');panel(ax[0,1],'b','差模响应')
    note(ax[0,1],'两种矩阵方法重合',(.98,.92))
    ax[1,0].set(xlim=(0,2),ylim=(-.035,.035),xlabel='末段窗口内时间（ms）',ylabel='环 1 功率纹波（mW）');panel(ax[1,0],'c','较快控制的功率纹波代价')
    vals=[INN['nominal'][m]['differential_IAE_pm_ms'] for m in METHODS]
    bars=ax[1,1].bar(np.arange(4),vals,width=.6,color=FILLS,edgecolor=COLORS,linewidth=.7)
    for i,y in enumerate(vals):ax[1,1].text(i,y+.8,f'{y:.2f}',ha='center',va='bottom',fontsize=8)
    ax[1,1].set(xlim=(-.55,3.55),ylim=(0,38),ylabel=r'$J_{\mathrm{IAE}}$（pm·ms）',xticks=np.arange(4),xticklabels=['独立','高增益','矩阵','受限'])
    panel(ax[1,1],'d','局部扰动误差积分')
    method_legend(fig)
    assert np.allclose(nominal['decoupled']['detuning1_nm'],nominal['constrained']['detuning1_nm'])
    save(fig,'07_coupled_control_ablation',[f'data/cascade_{m}.csv' for m in METHODS]+['data/innovation_metrics.json'])

    coupling=mixed('cascade_coupling_sweep.csv');delay=mixed('cascade_delay_sweep.csv');paired=mixed('cascade_paired_100.csv')
    pairs={}
    for row in paired:pairs.setdefault(int(row['trial']),{})[row['method']]=float(row['IAE_pm_ms'])
    ratio=np.array([v['constrained']/v['independent'] for k,v in sorted(pairs.items())])
    assert len(ratio)==100 and np.sum(ratio<1)==83
    fig,ax=canvas(1,3,3.0)
    for i,m in enumerate(METHODS):
        rows=[v for v in coupling if v['method']==m]
        method_line(ax[0],i,[float(v['rho']) for v in rows],[float(v['IAE_pm_ms']) for v in rows])
        rows=[v for v in delay if v['method']==m]
        method_line(ax[2],i,[float(v['readout_delay_us']) for v in rows],[float(v['late_mean_dB']) for v in rows])
    ax[0].set(xlim=(0,.8),ylim=(0,410),xlabel='热耦合系数',ylabel=r'$J_{\mathrm{IAE}}$（pm·ms）');ax[0].set_xticks([0,.4,.8]);panel(ax[0],'a','耦合强度')
    ax[1].hist(ratio,bins=12,color=PALETTE['blue'],edgecolor=BLUE,linewidth=.6)
    ax[1].axvline(1,color='#858F99',ls='--',lw=.85)
    ax[1].set(xlim=(0,1.6),ylim=(0,23),xlabel='误差积分比\n受限 / 独立',ylabel='配对样本数')
    ax[1].set_xticks([0,.5,1,1.5]);panel(ax[1],'b','100 组配对样本')
    note(ax[1],'83 组改善\n17 组未改善',(.97,.95))
    ax[2].set_yscale('log');ax[2].set(xlim=(0,50),ylim=(1e-6,20),xlabel='读出延迟（μs）',ylabel='末段平均损耗（dB）')
    ax[2].set_xticks([0,20,40]);ax[2].yaxis.set_major_locator(LogLocator(base=10,subs=[1],numticks=5))
    panel(ax[2],'c','检测延迟');note(ax[2],'对数纵轴',(.02,.95),ha='left')
    method_legend(fig)
    save(fig,'08_robustness_tradeoffs',['data/cascade_coupling_sweep.csv','data/cascade_paired_100.csv','data/cascade_delay_sweep.csv'])

    fig,ax=canvas(height=2.8)
    for i,m in enumerate(METHODS):
        v=read(f'cascade_unreachable_{m}.csv')
        method_line(ax[0],i,v['time_s']*1e3,v['cascade_excess_loss_dB'])
        method_line(ax[1],i,v['time_s']*1e3,np.hypot(v['detuning1_nm'],v['detuning2_nm'])*1e3)
    ax[0].set(xlim=(0,8),ylim=(-.1,4.8),xlabel='时间（ms）',ylabel='双环附加损耗（dB）');panel(ax[0],'a','不可达工况的光损耗')
    ax[1].set(xlim=(0,8),ylim=(-2,175),xlabel='时间（ms）',ylabel='失谐向量二范数（pm）');panel(ax[1],'b','剩余失谐')
    for a in ax:
        a.axvline(4,color='#A7B0B7',lw=.8,ls=':');a.set_xticks([0,2,4,6,8])
    method_legend(fig)
    save(fig,'09_bounded_allocation',[f'data/cascade_unreachable_{m}.csv' for m in METHODS])

    after={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in DATA.iterdir() if p.is_file()}
    assert before==after,'Original data must not be mutated by plotting'
    style={'preset':PRESET,'source':'academic-figure reference-image-styles, user reference saved 2026-12-08',
           'original_fill_hex':PALETTE,'derived_stroke_hex':STROKES,
           'white_contrast':{k:contrast_ratio(v) for k,v in STROKES.items()},
           'method_mapping':{m:dict(fill=f,stroke=c,linestyle=s,marker=k)
                             for m,f,c,s,k in zip(METHODS,FILLS,COLORS,STYLES,MARKERS)},
           'axes':'thin four-sided box, no grid',
           'continuous_color_scale':'separate sequential thermal_blue, labeled 40–80 pm/K'}
    (AUX/'materials_pastel_style.json').write_text(json.dumps(style,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    report={'font':FONT,'style':style,'original_data_files_unchanged':len(before),
            'original_data_sha256':before,'figures':checks,
            'checks':{'paired_samples_retained':100,'paired_improved':83,'paired_not_improved':17,
                      'single_samples_retained':200,'svg_text_editable':True,
                      'no_smoothing_or_decimation':True,'model_rerun':False}}
    (AUX/'figure_checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'figures_redrawn':len(checks),'font':FONT,'data_unchanged':len(before)},ensure_ascii=False))

if __name__=='__main__':main()
