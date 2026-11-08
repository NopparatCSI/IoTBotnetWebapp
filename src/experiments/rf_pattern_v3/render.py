from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_pattern_v3'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def load(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
def save(fig,n):
    p=OUT/'figures';p.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(p/(n+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    f=load('findings.json');rows=load('policy_summary.json');variants=['baseline','weighted','validation_guard_selected'];labels=['baseline','weighted','VM selected'];colors=['#176b96','#d06b34','#6a8e4c']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25})
    fig,axes=plt.subplots(1,3,figsize=(15,4.8))
    for ax,field,title in [(axes[0],'mean_device_FPR','Equal-device mean FPR'),(axes[1],'worst_block_FPR','Worst held block FPR'),(axes[2],'FN','Missed attack evaluations')]:
        for i,v in enumerate(variants):
            vals=[next(r[field] for r in rows if r['scope']=='conditional_held_block' and r['variant']==v and r['arm']==a)*(1 if field=='FN' else 100) for a in ['binary','multiclass']];xx=np.arange(2)+(i-1)*.23;ax.bar(xx,vals,.22,color=colors[i],label=labels[i])
            for x,y in zip(xx,vals):ax.text(x,y,f'{y:,.0f}' if field=='FN' else f'{y:.3f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(2),xticklabels=['Binary','RF11'],title=title,ylabel='Evaluation instances' if field=='FN' else 'Rate (%)');ax.legend(fontsize=7);ax.grid(axis='y');ax.margins(y=.25)
    fig.suptitle('Nine fixed development jobs; unchanged C4 calibration recipe for all models');fig.tight_layout();save(fig,'01_held_results')
    novel=load('novel_input_summary.json');classes=['gafgyt_tcp','gafgyt_udp','mirai_udpplain'];fig,axes=plt.subplots(1,2,figsize=(13,5))
    for ax,arm in zip(axes,['binary','multiclass']):
        for i,v in enumerate(variants):
            vals=[next(r['equal_device_recall'] for r in novel if r['scope']=='conditional_held_block' and r['variant']==v and r['arm']==arm and r['subgroup']=='unmatched' and r['class_id']==c)*100 for c in classes];xx=np.arange(3)+(i-1)*.24;ax.bar(xx,vals,.23,color=colors[i],label=labels[i])
            for x,y in zip(xx,vals):ax.text(x,y,f'{y:.2f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(3),xticklabels=['Gafgyt TCP','Gafgyt UDP','Mirai UDPplain'],ylim=(0,116),ylabel='Equal-device detection Recall (%)',title=arm);ax.legend(fontsize=8);ax.grid(axis='y')
    fig.suptitle('Inputs unmatched to actual RF training vectors; subgroup sizes differ');fig.tight_layout();save(fig,'02_unmatched')
    guards=load('subgroup_guards.json');fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    vals=[f['selection_counts'][a].get('weighted',0) for a in ['binary','multiclass']];axes[0].bar(range(2),vals,color=colors[1],width=.5)
    for x,y in enumerate(vals):axes[0].text(x,y,str(y),ha='center',va='bottom')
    axes[0].set(xticks=range(2),xticklabels=['Binary','RF11'],ylim=(0,10),title='VM selection: jobs choosing weighted RF',ylabel='Jobs / 9');axes[0].grid(axis='y')
    for i,field in enumerate(['original_engineering_gate_passed','subgroup_guard_passed','exploratory_success']):
        vals=[sum(r[field] for r in guards if r['variant']=='validation_guard_selected' and r['arm']==a) for a in ['binary','multiclass']];xx=np.arange(2)+(i-1)*.24;axes[1].bar(xx,vals,.23,color=colors[i],label=['Original gate','Novel subgroup guard','Gate + guard + target gain'][i])
        for x,y in zip(xx,vals):axes[1].text(x,y,str(y),ha='center',va='bottom',fontsize=9)
    axes[1].set(xticks=range(2),xticklabels=['Binary','RF11'],ylim=(0,12),title='Held checks for VM-selected models',ylabel='Jobs / 9');axes[1].legend(fontsize=8);axes[1].grid(axis='y');fig.tight_layout();save(fig,'03_selection_guards')
    sens=load('sensitivity_summary.json');fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    for ax,field,title in [(axes[0],'maximum_FPR_change','Largest FPR jump'),(axes[1],'maximum_class_change','Largest class Recall jump')]:
        for i,v in enumerate(variants):
            vals=[next(r[field] for r in sens if r['scope']=='conditional_held_block' and r['variant']==v and r['arm']==a)*100 for a in ['binary','multiclass']];xx=np.arange(2)+(i-1)*.24;ax.bar(xx,vals,.23,color=colors[i],label=labels[i])
            for x,y in zip(xx,vals):ax.text(x,y,f'{y:.3f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(2),xticklabels=['Binary','RF11'],title=title,ylabel='Absolute change (percentage points)');ax.legend(fontsize=8);ax.grid(axis='y');ax.margins(y=.23)
    fig.suptitle('One adjacent score group chosen from calibration only, evaluated on held blocks');fig.tight_layout();save(fig,'04_sensitivity');print('Rendered four figures',flush=True)


if __name__=='__main__':main()
