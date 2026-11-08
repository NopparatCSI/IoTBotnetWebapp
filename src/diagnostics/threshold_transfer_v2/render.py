from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/threshold_transfer_v2'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    d=OUT/'figures';d.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(d/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    f=load('findings.json');rows=load('policy_summary.json');held=[r for r in rows if r['scope']=='conditional_held_block' and r['policy'] in ('C4_reference','nested_selected')];colors=['#176b96','#d06b34'];labels=['Binary RF','RF11']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25})
    fig,axes=plt.subplots(1,3,figsize=(15,4.8))
    for ax,field,title in [(axes[0],'equal_device_mean_FPR','Equal-device mean FPR'),(axes[1],'worst_block_FPR','Worst held block FPR'),(axes[2],'held_gate_jobs_passed_arm','Jobs passing the unchanged gate')]:
        for k,policy in enumerate(['C4_reference','nested_selected']):
            r=[next(r for r in held if r['arm']==arm and r['policy']==policy) for arm in ['binary','multiclass']];vals=[x[field]*(1 if field=='held_gate_jobs_passed_arm' else 100) for x in r];xx=np.arange(2)+(k-.5)*.32;ax.bar(xx,vals,.3,color=colors[k],label='baseline' if k==0 else 'nested selected')
            for x,v in zip(xx,vals):ax.text(x,v,f'{v:.3f}' if field!='held_gate_jobs_passed_arm' else str(int(v)),ha='center',va='bottom',fontsize=9)
        ax.set(xticks=range(2),xticklabels=labels,title=title,ylabel='Jobs / 27' if field=='held_gate_jobs_passed_arm' else 'Rate (%)');ax.grid(axis='y');ax.margins(y=.22);ax.legend(fontsize=8)
    axes[1].axhline(2,color='#963b42',ls='--',lw=1);fig.suptitle(f'Frozen models, new calibration recipe only; both-arm gates: {f["baseline_gate_passed"]}/27 to {f["selected_gate_passed"]}/27');fig.tight_layout();save(fig,'01_FPR_gate')
    fig,axes=plt.subplots(1,2,figsize=(12,4.8))
    for ax,field,title in [(axes[0],'FP','Change in benign false alerts'),(axes[1],'FN','Change in missed attacks')]:
        values=[]
        for arm in ['binary','multiclass']:
            b=next(r for r in held if r['arm']==arm and r['policy']=='C4_reference');c=next(r for r in held if r['arm']==arm and r['policy']=='nested_selected');values.append(c[field]-b[field])
        ax.bar(range(2),values,color=colors,width=.5);ax.axhline(0,color='#444',lw=.8)
        for i,v in enumerate(values):ax.annotate(f'{v:+,}',(i,v),xytext=(0,5 if v>=0 else -14),textcoords='offset points',ha='center')
        ax.set(xticks=range(2),xticklabels=labels,title=title,ylabel='Selected minus baseline (evaluation instances)');ax.grid(axis='y');ax.margins(y=.25)
    fig.suptitle('Held blocks: stricter cutoffs trade fewer false alerts for more missed attacks');fig.tight_layout();save(fig,'02_tradeoff')
    novel=load('novel_input_summary.json');classes=['gafgyt_tcp','gafgyt_udp','mirai_udpplain'];fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    for ax,arm in zip(axes,['binary','multiclass']):
        for k,policy in enumerate(['C4_reference','nested_selected']):
            vals=[next(r['equal_device_alert_rate'] for r in novel if r['scope']=='conditional_held_block' and r['arm']==arm and r['policy']==policy and r['subgroup']=='unmatched' and r['class_id']==c)*100 for c in classes];ax.bar(np.arange(3)+(k-.5)*.32,vals,.3,color=colors[k],label='baseline' if k==0 else 'nested selected')
            for x,v in zip(np.arange(3)+(k-.5)*.32,vals):ax.text(x,v,f'{v:.2f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(3),xticklabels=['Gafgyt TCP','Gafgyt UDP','Mirai UDPplain'],title=arm,ylabel='Equal-device class Recall (%)',ylim=(0,112));ax.legend(fontsize=8);ax.grid(axis='y')
    fig.suptitle('Inputs unmatched to actual RF training vectors (float32); group sizes differ');fig.tight_layout();save(fig,'03_unmatched')
    sens=load('sensitivity_summary.json');fig,axes=plt.subplots(1,2,figsize=(12.5,4.8))
    for ax,field,title in [(axes[0],'maximum_absolute_FPR_change','Largest FPR jump'),(axes[1],'maximum_class_recall_change','Largest class Recall jump')]:
        for k,policy in enumerate(['C4_reference','nested_selected']):
            vals=[next(r[field] for r in sens if r['scope']=='conditional_held_block' and r['arm']==arm and r['policy']==policy)*100 for arm in ['binary','multiclass']];ax.bar(np.arange(2)+(k-.5)*.32,vals,.3,color=colors[k],label='baseline' if k==0 else 'nested selected')
            for x,v in zip(np.arange(2)+(k-.5)*.32,vals):ax.text(x,v,f'{v:.3f}',ha='center',va='bottom',fontsize=9)
        ax.set(xticks=range(2),xticklabels=labels,title=title,ylabel='Absolute change (percentage points)');ax.legend(fontsize=8);ax.grid(axis='y');ax.margins(y=.22)
    fig.suptitle('Cross one observed calibration score group around each frozen cutoff; diagnostic only');fig.tight_layout();save(fig,'04_sensitivity');print('Rendered four figures',flush=True)


if __name__=='__main__':main()
