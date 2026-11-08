from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_inner_device_v4'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap


def load(n):return json.loads((OUT/n).read_text(encoding='utf-8-sig'))
def save(fig,n):
    d=OUT/'figures';d.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(d/(n+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    f=load('findings.json');inner=load('inner_summary.json');choices=load('selection_decisions.json');rows=load('policy_summary.json');novel=load('novel_input_summary.json');colors=['#176b96','#d06b34','#6a8e4c'];jobs=['fold_01_seed_44','fold_04_seed_44','fold_05_seed_44']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25})
    fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    for ax,arm in zip(axes,['binary','multiclass']):
        for i,family in enumerate(['baseline','weighted']):
            values=[max(r['FPR'] for r in inner if r['job']==j and r['arm']==arm and r['family']==family)*100 for j in jobs];xx=np.arange(3)+(i-.5)*.32;ax.bar(xx,values,.3,color=colors[i],label=family)
            for x,y in zip(xx,values):ax.text(x,y,f'{y:.3f}',ha='center',va='bottom',fontsize=9)
        ax.axhline(1.2,color='#963b42',ls='--',lw=1,label='Device guard 1.2%');ax.set(xticks=range(3),xticklabels=['Fold01 / s44','Fold04 / s44','Fold05 / s44'],ylabel='Worst inner evaluated-device aggregate FPR (%)',title=arm);ax.legend(fontsize=8);ax.grid(axis='y');ax.margins(y=.25)
    fig.suptitle('Original training devices only: 3 fit / 1 calibration / 1 full-device evaluation');fig.tight_layout();save(fig,'01_inner_transfer')
    columns=['absolute_block_FPR','absolute_device_FPR','overall_macro_recall','overall_class_recall','unmatched_class_recall','type_macro_F1','target_coverage','useful','objective_improved'];data=[];names=[]
    for d in choices:
        data.append([(.5 if k=='type_macro_F1' and d['arm']=='binary' else float(d['guards'][k])) if k!='objective_improved' else float(d[k]) for k in columns]);names.append(d['fold_id'].replace('fold_','F')+' / '+d['arm']+' / '+d['selected_family'])
    fig,ax=plt.subplots(figsize=(13,5.4));ax.imshow(data,cmap=ListedColormap(['#e6aaa3','#d5d8dc','#9bc6ad']),vmin=0,vmax=1,aspect='auto')
    for i,row in enumerate(data):
        for k,v in enumerate(row):ax.text(k,i,'N/A' if v==.5 else 'yes' if v==1 else 'no',ha='center',va='center',fontsize=9)
    ax.set(xticks=range(len(columns)),xticklabels=['Block FPR','Device FPR','Macro Recall','Class Recall','Novel Recall','Type F1','Target support','Useful','Novel gain'],yticks=range(len(names)),yticklabels=names,title='Weighted-family eligibility from paired inner evaluations; all required guards plus gain');plt.setp(ax.get_xticklabels(),rotation=30,ha='right');fig.tight_layout();save(fig,'02_selection')
    variants=['baseline','VM_selected_v3','inner_selected_v4'];labels=['Baseline','VM selected v3','Inner selected v4'];fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    for ax,field,title in [(axes[0],'mean_device_FPR','Equal-device mean FPR'),(axes[1],'FN','Missed attack evaluations')]:
        for i,v in enumerate(variants):
            vals=[next(r[field] for r in rows if r['scope']=='conditional_held_block' and r['arm']==a and r['variant']==v)*(1 if field=='FN' else 100) for a in ['binary','multiclass']];xx=np.arange(2)+(i-1)*.24;ax.bar(xx,vals,.23,color=colors[i],label=labels[i])
            for x,y in zip(xx,vals):ax.text(x,y,f'{y:,.0f}' if field=='FN' else f'{y:.4f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(2),xticklabels=['Binary','RF11'],title=title,ylabel='Repeated evaluation instances' if field=='FN' else 'Rate (%)');ax.grid(axis='y');ax.legend(fontsize=8);ax.margins(y=.25)
    fig.suptitle('Replay of the same three seed44 development jobs: unchanged V3 full models and C4');fig.tight_layout();save(fig,'03_outer_replay')
    classes=['gafgyt_tcp','gafgyt_udp','mirai_udpplain'];fig,axes=plt.subplots(1,2,figsize=(13,4.9))
    for ax,arm in zip(axes,['binary','multiclass']):
        for i,v in enumerate(variants):
            vals=[next(r['equal_device_recall'] for r in novel if r['scope']=='conditional_held_block' and r['arm']==arm and r['variant']==v and r['class_id']==c)*100 for c in classes];xx=np.arange(3)+(i-1)*.24;ax.bar(xx,vals,.23,color=colors[i],label=labels[i])
            for x,y in zip(xx,vals):ax.text(x,y,f'{y:.2f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=range(3),xticklabels=['Gafgyt TCP','Gafgyt UDP','Mirai UDPplain'],title=arm,ylabel='Equal-device detection Recall (%)',ylim=(0,118));ax.legend(fontsize=8);ax.grid(axis='y')
    fig.suptitle('Outer unmatched groups use the full-five-device training reference, not the inner reference');fig.tight_layout();save(fig,'04_unmatched');print('Rendered four figures',flush=True)


if __name__=='__main__':main()
