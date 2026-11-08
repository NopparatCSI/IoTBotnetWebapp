"""Separate plotting runtime so its dependencies do not affect score analysis."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/score_shift_v8'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
FAMILIES=['baseline','weighted','leaf5','leaf20'];COLORS={'source benign':'#3476bb','Ennio benign':'#d33f49','common TCP':'#159879','common UDP':'#b98014'}
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.2})
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=155,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)

curves=read('plot_curves.json');summary=read('score_summary.json');common=read('common_TCP_UDP.json')
for fit,short,num in [('fit_08','Danmini',1),('fit_05','Ecobee',2)]:
    fig,axes=plt.subplots(2,4,figsize=(16,8),sharex=True,sharey=True)
    for i,arm in enumerate(('binary','multiclass')):
        for j,family in enumerate(FAMILIES):
            ax=axes[i,j];rs=[r for r in curves if (r['fit_id'],r['arm'],r['family'])==(fit,arm,family)]
            for r in rs:ax.step(r['scores'],r['CDF'],where='post',color=COLORS[r['group']],label=r['group'],lw=1.5)
            s=next(r for r in summary if (r['fit_id'],r['arm'],r['family'])==(fit,arm,family))
            ax.axvline(s['source_cutoff'],color='#333333',ls='--',lw=1.3,label='Source cutoff')
            ax.axvline(s['oracle_cutoff'],color='#8d54a2',ls=':',lw=1.6,label='Ennio oracle (diagnostic)')
            ax.set_title(f"{'Binary' if arm=='binary' else 'RF11'} / {family}\nEnnio FPR {100*s['target_FPR']:.1f}%")
            ax.set_xlim(-.02,1.03);ax.set_ylim(-.02,1.03)
            if i==1:ax.set_xlabel('Attack score')
            if j==0:ax.set_ylabel('Cumulative fraction')
    handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,bbox_to_anchor=(.5,.005),frameon=False)
    fig.suptitle(f'{short} calibration -> Ennio | fold04 / seed44 | fixed common-unmatched TCP / UDP',fontsize=15)
    fig.text(.5,.105,'Each panel uses its own fitted model. Ennio oracle reuses target benign rows; it is not a deployable cutoff.',ha='center',fontsize=10)
    fig.tight_layout(rect=(0,.14,1,.94));save(fig,f'0{num}_ECDF_{short}')

fig,axes=plt.subplots(2,2,figsize=(13,9),sharey=True)
for i,arm in enumerate(('binary','multiclass')):
    for j,fit in enumerate(('fit_08','fit_05')):
        ax=axes[i,j];x=np.arange(4)
        for ci,cid in enumerate((4,5)):
            rr=[next(r for r in common if (r['fit_id'],r['arm'],r['family'],r['class_index'])==(fit,arm,f,cid)) for f in FAMILIES]
            for offset,key,label,alpha in [(-.16,'source_recall','source',1),(.16,'oracle_recall','oracle',.42)]:
                ax.plot(x+offset,[r[key]*100 for r in rr],marker='o' if cid==4 else 's',ls='-' if key=='source_recall' else '--',color=COLORS['common TCP' if cid==4 else 'common UDP'],alpha=alpha,label=f"{'TCP' if cid==4 else 'UDP'} {label}")
        ax.set_xticks(x,FAMILIES);ax.set_ylim(-3,103);ax.set_ylabel('Common-unmatched recall (%)')
        ax.set_title(f"{'Binary' if arm=='binary' else 'RF11'} / {'Danmini' if fit=='fit_08' else 'Ecobee'} -> Ennio")
        ax.legend(ncol=2,fontsize=9)
fig.suptitle('Raising the cutoff using target benign: false-alarm / attack-recall tradeoff',fontsize=14)
fig.text(.5,.015,'Oracle is descriptive only: target benign reused; same Ennio rows recur across models. No independent test or adoption.',ha='center',fontsize=10)
fig.tight_layout(rect=(0,.05,1,.95));save(fig,'03_oracle_tradeoff')
print('Rendered 3 PNG and 3 SVG figures')
