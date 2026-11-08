"""Research figures in an isolated plotting process, never the model runtime."""
from pathlib import Path
import sys,json,csv
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/multidevice_measurements_v1'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def table(name):
    with (OUT/name).open(encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def save(fig,name):
    d=OUT/'figures';d.mkdir(exist_ok=True);fig.savefig(d/(name+'.png'),dpi=165,bbox_inches='tight',facecolor='white');fig.savefig(d/(name+'.svg'),bbox_inches='tight',facecolor='white');plt.close(fig)


def main():
    f=json.loads((OUT/'findings.json').read_text(encoding='utf-8-sig'))
    if f['status']!='complete' or f['test_inference']:raise PermissionError('Complete development-only measurements required')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25,'axes.titleweight':'bold'})
    rows=[r for r in f['AE_attribution'] if r['scope']=='conditional_held_block'];fig,axes=plt.subplots(1,2,figsize=(13,4.8));colors=['#176b96','#d66c31','#579460']
    for k,(field,label) in enumerate([('TP_shift','RF cutoff change'),('TP_AE_increment','AE at fixed RF'),('TP_net','Net OR vs E1')]):
        xx=np.arange(2)+(k-1)*.23;values=[r[field] for r in rows];axes[0].bar(xx,values,.22,label=label,color=colors[k])
        for x,v in zip(xx,values):axes[0].annotate(f'{v:+,}',(x,v),ha='center',xytext=(0,4 if v>=0 else -12),textcoords='offset points',fontsize=8)
    axes[0].set_yscale('symlog',linthresh=10);axes[0].margins(y=.22);axes[0].set_ylabel('TP change (symmetric log scale)');axes[0].set_title('Separate RF cutoff movement from AE contribution');axes[0].set_xticks([0,1],[r['arm'] for r in rows]);axes[0].axhline(0,color='#333',lw=.7);axes[0].legend(fontsize=8);axes[0].grid(axis='y')
    vals=[r['FP_AE_increment'] for r in rows];axes[1].bar(range(2),vals,color='#d66c31',width=.5)
    for i,v in enumerate(vals):axes[1].text(i,v,f'{v:,}',ha='center',va='bottom')
    axes[1].set_xticks([0,1],[r['arm'] for r in rows]);axes[1].set_ylabel('Additional benign false alerts');axes[1].set_title('FP cost of AE with the RF cutoff fixed');axes[1].grid(axis='y');axes[1].set_ylim(0,max(vals)*1.18+1)
    fig.suptitle('C4 / 1% budget: conditional held blocks; counts are repeated evaluation instances',fontsize=11);fig.tight_layout();save(fig,'01_AE_attribution')
    modes=['E1_RF','E2_AE','E3_OR_vary_RF','E3_OR_vary_AE'];labels=['RF-only','AE-only','OR: vary RF','OR: vary AE'];fig,axes=plt.subplots(1,2,figsize=(13,4.8))
    for ax,field,title in [(axes[0],'maximum_absolute_FPR_change_pp','Largest FPR change'),(axes[1],'maximum_absolute_macro_recall_change_pp','Largest macro attack Recall change')]:
        for k,arm in enumerate(['binary','multiclass']):
            rows=[next(r for r in f['sensitivity'] if r['scope']=='conditional_held_block' and r['arm']==arm and r['mode']==m) for m in modes]
            xx=np.arange(4)+(k-.5)*.34;vals=[r[field] for r in rows];ax.bar(xx,vals,.32,label=arm,color=colors[k])
            for x,v in zip(xx,vals):ax.text(x,v,f'{v:.3g}',ha='center',va='bottom',fontsize=8)
        ax.set_xticks(range(4),labels,rotation=12);ax.set_ylabel('Absolute change (percentage points)');ax.set_title(title);ax.grid(axis='y');ax.legend(fontsize=8)
        ax.margins(y=.18)
    fig.suptitle('Move one observed calibration score group across a frozen cutoff; hypothetical only',fontsize=11);fig.tight_layout();save(fig,'02_threshold_sensitivity')
    classes=table('overlap_by_class.csv');fig,axes=plt.subplots(1,2,figsize=(15,5.3));names=[r for r in ['gafgyt_combo','gafgyt_junk','gafgyt_scan','gafgyt_tcp','gafgyt_udp','mirai_ack','mirai_scan','mirai_syn','mirai_udp','mirai_udpplain']]
    for ax,arm in zip(axes,['binary','multiclass']):
        for k,group in enumerate(['matched','unmatched']):
            rows=[next(r for r in classes if r['scope']=='conditional_held_block' and r['arm']==arm and r['method']=='E1_RF' and r['reference']=='rf_train' and r['fingerprint_precision']=='hash32' and r['subgroup']==group and r['class_id']==c) for c in names]
            vals=[float(r['equal_device_alert_rate'])*100 if r['equal_device_alert_rate'] else np.nan for r in rows];ax.plot(range(10),vals,marker='o',ms=4,color=colors[k],label=group)
            for i,v in enumerate(vals):
                if np.isnan(v):ax.text(i,1,'N/A',rotation=90,ha='center',fontsize=7,color=colors[k])
        ax.set_xticks(range(10),names,rotation=58,ha='right');ax.set_ylim(0,102);ax.set_ylabel('Class attack Recall (%)');ax.set_title(arm);ax.legend(fontsize=8);ax.grid()
    fig.suptitle('RF-only / C4 / 1%: matched to actual RF train vectors (float32), conditional held blocks',fontsize=11);fig.tight_layout();save(fig,'03_overlap_recall')
    print('Three PNG/SVG figures rendered')


if __name__=='__main__':main()
