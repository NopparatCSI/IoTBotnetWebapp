from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_leaf_v7'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

FAMILIES=['baseline','weighted','leaf5','leaf20'];LABELS={'baseline':'Baseline leaf1','weighted':'Weighted leaf1','leaf5':'Leaf5','leaf20':'Leaf20'}
SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Samsung_SNH_1011_N_Webcam':'Samsung','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    path=OUT/'figures';path.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(path/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    points=load('route_summary.json');paired=load('paired_changes.json');common=load('common_summary.json');decisions=load('decisions.json');devices=sorted({r['evaluation_device'] for r in points});colors=['#237296','#a2b5bf','#c8793e','#67925c']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.22})
    fig,axes=plt.subplots(1,2,figsize=(14.5,5.3))
    for ax,arm in zip(axes,['binary','multiclass']):
        for k,family in enumerate(FAMILIES):
            values=[max(r['FPR'] for r in points if (r['arm'],r['family'],r['evaluation_device'])==(arm,family,d))*100 for d in devices];x=np.arange(5)+(k-1.5)*.2
            ax.bar(x,values,.19,color=colors[k],label=LABELS[family])
            for a,b in zip(x,values):ax.text(a,b+.25,f'{b:.1f}',ha='center',va='bottom',fontsize=7,rotation=90 if b<3 else 0)
        ax.axhline(1.2,color='#ac4248',ls='--',lw=1,label='Device guard 1.2%');ax.set(xticks=range(5),xticklabels=[SHORT[d] for d in devices],ylim=(0,108),ylabel='Worst FPR across four calibration directions (%)',title='Binary' if arm=='binary' else 'RF11');plt.setp(ax.get_xticklabels(),rotation=25,ha='right');ax.legend(fontsize=8,loc='upper left');ax.grid(axis='y')
    fig.suptitle('Single-factor leaf regularization: identical fit3 rows, features and rotation design\nWeighted leaf1 is an existing context reference; leaf5/20 are unweighted candidates',fontsize=12);fig.tight_layout();save(fig,'01_FPR')
    fig,axes=plt.subplots(1,2,figsize=(13,5.5))
    for ax,arm in zip(axes,['binary','multiclass']):
        for family,color,marker in [('leaf5',colors[2],'o'),('leaf20',colors[3],'^')]:
            rs=[r for r in paired if (r['arm'],r['family'])==(arm,family)];ax.scatter([r['FPR_change_pp'] for r in rs],[r['FN_change'] for r in rs],c=color,marker=marker,s=55,alpha=.8,edgecolors='white',label=LABELS[family])
        ax.axvline(0,ls='--',color='#8996a1',lw=1);ax.axhline(0,ls='--',color='#8996a1',lw=1);ax.set_yscale('symlog',linthresh=1);ax.set(xlabel='FPR change versus baseline (percentage points)',ylabel='Missed attack row change versus baseline',title='Binary' if arm=='binary' else 'RF11');ax.grid();ax.legend(fontsize=9);ax.margins(.15)
    fig.suptitle('Paired route changes: lower false alarms lie left; fewer missed attacks lie below\nSame held rows / source calibration rows; repeated evaluations are not independent incidents',fontsize=12);fig.tight_layout();save(fig,'02_tradeoff')
    columns=['device_FPR','block_FPR','macro_recall','class_recall','actual_unmatched_recall','common_unmatched_recall','type_F1','target_coverage','useful','eligible'];data=[];names=[]
    for arm in ('binary','multiclass'):
        for family in FAMILIES:
            d=decisions[arm]['candidates'][family];data.append([.5 if arm=='binary' and c=='type_F1' else float(d['eligible'] if c=='eligible' else d['guards'][c]) for c in columns]);names.append(('Binary' if arm=='binary' else 'RF11')+' / '+LABELS[family])
    fig,ax=plt.subplots(figsize=(14,6.4));ax.imshow(data,cmap=ListedColormap(['#e2a39e','#d7dbe0','#9ac6ad']),vmin=0,vmax=1,aspect='auto')
    for i,row in enumerate(data):
        for j,v in enumerate(row):ax.text(j,i,'N/A' if v==.5 else 'yes' if v else 'no',ha='center',va='center',fontsize=9)
    ax.set(xticks=range(10),xticklabels=['Device FPR','Block FPR','Macro Recall','Class Recall','Actual unmatched','Common unmatched','Type F1','Held coverage','Useful','Eligible'],yticks=range(len(names)),yticklabels=names,title='All frozen quality gates must pass; no automatic baseline fallback');plt.setp(ax.get_xticklabels(),rotation=30,ha='right');fig.tight_layout();save(fig,'03_selection')
    fig,axes=plt.subplots(2,2,figsize=(12.5,9),constrained_layout=True)
    for i,arm in enumerate(['binary','multiclass']):
        for j,(field,title) in enumerate([('mean_device_recall','Source-cutoff detection Recall'),('mean_device_auc','Threshold-independent ROC AUC')]):
            ax=axes[i,j]
            for k,(cls,color,label) in enumerate([('gafgyt_tcp','#c5773e','TCP'),('gafgyt_udp','#317c9b','UDP')]):
                vals=[next(r[field] for r in common if (r['arm'],r['family'],r['class_id'])==(arm,f,cls)) for f in FAMILIES];vals=[v*(100 if field=='mean_device_recall' else 1) for v in vals];xx=np.arange(4)+(k-.5)*.32;bars=ax.bar(xx,vals,.3,color=color,label=label)
                for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,v,f'{v:.1f}' if field=='mean_device_recall' else f'{v:.3f}',ha='center',va='bottom',fontsize=8)
            ax.set(xticks=range(4),xticklabels=['Base1','Weight1','Leaf5','Leaf20'],ylim=(0,108 if field=='mean_device_recall' else 1.08),ylabel='Recall (%)' if field=='mean_device_recall' else 'ROC AUC',title=('Binary' if arm=='binary' else 'RF11')+' / '+title);ax.grid(axis='y')
            if (i,j)==(0,0):ax.legend(fontsize=8)
    fig.suptitle('Fixed common-unmatched TCP / UDP rows: recall and score ranking\nEqual held-device means after averaging calibration rotations; AUC is reporting-only',fontsize=12);save(fig,'04_common');print('Rendered four leaf pilot figures',flush=True)


if __name__=='__main__':main()
