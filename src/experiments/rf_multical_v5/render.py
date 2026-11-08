from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_multical_v5'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Philips_B120N10_Baby_Monitor':'Philips',
       'Provision_PT_737E_Security_Camera':'Provision737','Provision_PT_838_Security_Camera':'Provision838','Samsung_SNH_1011_N_Webcam':'Samsung',
       'SimpleHome_XCS7_1002_WHT_Security_Camera':'SimpleHome1002','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    folder=OUT/'figures';folder.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(folder/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    points=[r for r in load('unit_metrics.json') if r['seed']==44];paired=[r for r in load('paired_effects.json') if r['seed']==44];selections=[r for r in load('selection_decisions.json') if r['seed']==44];losses=[r for r in load('class_tradeoffs.json') if r['seed']==44]
    colors=['#2a718f','#8fb6c8','#bc693c','#e0ab87'];jobs=['fold_01','fold_04','fold_05']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.22})
    fig,axes=plt.subplots(1,2,figsize=(14,5))
    for ax,arm in zip(axes,['binary','multiclass']):
        for i,(family,policy) in enumerate([('baseline','one'),('baseline','two'),('weighted','one'),('weighted','two')]):
            vals=[max(r['FPR'] for r in points if (r['fold_id'],r['arm'],r['family'],r['policy'])==(j,arm,family,policy))*100 for j in jobs];xx=np.arange(3)+(i-1.5)*.2
            ax.bar(xx,vals,.19,color=colors[i],label=family+' / '+policy)
            for x,y in zip(xx,vals):ax.text(x,y+.2,f'{y:.2f}',ha='center',va='bottom',fontsize=8,rotation=90 if y<2 else 0)
        ax.axhline(1.2,color='#9d3940',ls='--',lw=1,label='Device guard 1.2%');ax.set(xticks=range(3),xticklabels=['Fold01','Fold04','Fold05'],ylabel='Worst evaluated-device aggregate FPR (%)',title='Binary' if arm=='binary' else 'RF11',ylim=(0,108));ax.legend(fontsize=8,loc='upper left');ax.grid(axis='y')
    fig.suptitle('Pilot seed44: one vs two calibration devices on the same RF fitted with two devices');fig.tight_layout();save(fig,'01_FPR')
    fig,axes=plt.subplots(1,2,figsize=(13,5.2))
    for ax,arm in zip(axes,['binary','multiclass']):
        for family,color,marker in [('baseline',colors[0],'o'),('weighted',colors[2],'^')]:
            rs=[r for r in paired if (r['arm'],r['family'])==(arm,family)];ax.scatter([r['FP_removed'] for r in rs],[r['extra_FN'] for r in rs],label=family,color=color,marker=marker,s=55,alpha=.8,edgecolors='white')
        rs=[r for r in paired if r['arm']==arm];worst=max(rs,key=lambda r:r['extra_FN'])
        ax.annotate(SHORT[worst['evaluation_device']]+' / '+worst['family']+' / '+worst['fold_id'].replace('fold_','F'),xy=(worst['FP_removed'],worst['extra_FN']),xytext=(8,-18),textcoords='offset points',fontsize=8)
        ax.set_xscale('symlog',linthresh=1);ax.set_yscale('symlog',linthresh=1);ax.set(xlabel='False alarms removed by two-device cutoff',ylabel='Additional missed attack rows',title='Binary' if arm=='binary' else 'RF11');ax.legend();ax.grid();ax.margins(.2);ax.set_xlim(left=-.2);ax.set_ylim(bottom=-.2)
    fig.suptitle('Paired effects per model: reducing false alarms can increase missed attacks\nRepeated inner evaluation rows; not independent attack incidents',fontsize=12);fig.tight_layout();save(fig,'02_tradeoff')
    columns=['absolute_device_FPR','absolute_block_FPR','overall_macro_recall','overall_class_recall','unmatched_class_recall','own_one_device_recall','type_macro_F1','target_coverage','useful','improved'];values=[];names=[]
    for r in selections:
        values.append([(.5 if c=='type_macro_F1' and r['arm']=='binary' else float(r['guards'][c])) if c!='improved' else float(r[c]) for c in columns]);names.append(r['fold_id'].replace('fold_','F')+' / '+('RF11' if r['arm']=='multiclass' else 'Binary')+' / '+r['family'])
    fig,ax=plt.subplots(figsize=(14,7));ax.imshow(values,cmap=ListedColormap(['#e2a29d','#d3d7dc','#99c4ac']),vmin=0,vmax=1,aspect='auto')
    for i,row in enumerate(values):
        for j,v in enumerate(row):ax.text(j,i,'N/A' if v==.5 else 'yes' if v else 'no',ha='center',va='center',fontsize=8)
    ax.set(xticks=range(10),xticklabels=['Device FPR','Block FPR','Macro Recall','Class Recall','Unmatched Recall','Own-one Recall','Type F1','Support','Useful','Gain'],yticks=range(len(names)),yticklabels=names,title='Two-device candidate guards: all guards and gain required; no unqualified baseline fallback');plt.setp(ax.get_xticklabels(),rotation=30,ha='right');fig.tight_layout();save(fig,'03_selection')
    contexts=sorted({(r['fold_id'],r['evaluation_device']) for r in points});targets=['gafgyt_tcp','gafgyt_udp','mirai_udpplain'];fig,axes=plt.subplots(1,2,figsize=(15,9),constrained_layout=True)
    cmap=plt.get_cmap('YlOrRd').copy();cmap.set_bad('#d9dde1')
    for ax,arm in zip(axes,['binary','multiclass']):
        data=np.full((len(contexts),6),np.nan)
        for i,(fold,d) in enumerate(contexts):
            for j,(family,c) in enumerate([(f,c) for f in ('baseline','weighted') for c in targets]):
                rows=[r for r in losses if (r['fold_id'],r['evaluation_device'],r['arm'],r['family'],r['subgroup'],r['class_id'])==(fold,d,arm,family,'unmatched',c)]
                if rows and rows[0]['supported']:data[i,j]=100*rows[0]['recall_drop']
        im=ax.imshow(np.ma.masked_invalid(data),cmap=cmap,vmin=0,vmax=100,aspect='auto')
        for i,row in enumerate(data):
            for j,v in enumerate(row):ax.text(j,i,'N/A' if not np.isfinite(v) else f'{v:.1f}',ha='center',va='center',fontsize=8,color='white' if np.isfinite(v) and v>65 else '#172b3a')
        ax.set(xticks=range(6),xticklabels=['Base TCP','Base UDP','Base UDPplain','Weight TCP','Weight UDP','Weight UDPplain'],yticks=range(len(contexts)),yticklabels=[f.replace('fold_','F')+' / '+SHORT[d] for f,d in contexts],title='Binary' if arm=='binary' else 'RF11');plt.setp(ax.get_xticklabels(),rotation=35,ha='right')
    fig.colorbar(im,ax=list(axes),label='Unmatched Recall loss: one minus two (percentage points)',shrink=.65);fig.suptitle('Same-model unmatched detection Recall cost of adding a second calibration device\nOnly support ≥20 shown; absent / small groups are N/A',fontsize=12);save(fig,'04_unmatched');print('Rendered four v5 figures',flush=True)


if __name__=='__main__':main()
