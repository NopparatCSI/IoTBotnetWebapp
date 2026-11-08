"""Isolated plotting runtime; does not import ML packages."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/multidevice_measurements_4_6_v1'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    folder=OUT/'figures';folder.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(folder/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    f=load('findings.json');rank=load('ranking_metrics.json');ci=load('uncertainty_intervals.json');colors=['#176b96','#d06b34','#6a8e4c']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25})
    fig,axes=plt.subplots(2,2,figsize=(13,9))
    for row,key in enumerate(['fold_01_seed_44','fold_05_seed_42']):
        for i,score in enumerate(['rf_binary','rf_multiclass','ae']):
            r=next(r for r in rank if r['fold_id']+'_seed_'+str(r['seed'])==key and r['role']=='validation_model' and r['class_id']=='all_attack' and r['score']==score)
            with np.load(ROOT/r['curve_file']) as c:
                # Display decimation only; metrics and stored curves retain every distinct score.
                idx=np.unique(np.r_[np.arange(min(500,len(c['FPR']))),np.linspace(0,len(c['FPR'])-1,min(4000,len(c['FPR'])),dtype=int),np.flatnonzero(np.diff(c['FPR'])>.001)])
                axes[row,0].plot(c['FPR'][idx]*100,c['TPR'][idx]*100,color=colors[i],label=f'{score}: AUC {r["auc"]:.6f}')
                axes[row,1].plot(c['TPR'][idx]*100,c['precision'][idx]*100,color=colors[i],label=f'{score}: AP {r["AP"]:.6f}')
        name='Philips / fold 01 / seed 44' if row==0 else 'SimpleHome 1002 / fold 05 / seed 42'
        axes[row,0].set(xlim=(0,10),ylim=(0,101),xlabel='False-positive rate (%)',ylabel='Attack Recall (%)',title=name+' — ROC, FPR 0–10%')
        axes[row,1].set(xlim=(0,100),ylim=(0,101),xlabel='Attack Recall (%)',ylabel='Precision (%)',title=name+' — precision / recall')
        for ax in axes[row]:ax.legend(fontsize=8,loc='lower right');ax.grid()
    fig.suptitle('Diagnostic model-validation examples; these data were used for model selection',fontsize=12);fig.tight_layout();save(fig,'01_ROC_PR')
    rows=[r for r in f['ranking_summary'] if r['scope']=='threshold_device_score_ranking' and r['class_id']=='all_attack'];fig,axes=plt.subplots(1,3,figsize=(14,4.7))
    for ax,metric,title in zip(axes,['auc','balanced_AP','low_fpr_mean_TPR'],['ROC AUC','AP at a 50/50 class prior','Mean TPR in FPR 0–1%']):
        vals=[next(r for r in rows if r['score']==s)[metric] for s in ['rf_binary','rf_multiclass','ae']];ax.bar(range(3),vals,color=colors,width=.58)
        for x,v in enumerate(vals):ax.text(x,v+.015,f'{v:.6f}',ha='center',fontsize=9)
        ax.set(ylim=(0,1.12),xticks=range(3),xticklabels=['RF binary','RF11','AE'],title=title);ax.grid(axis='y')
    fig.suptitle('Equal-device mean of context metrics; threshold-device scores, development only');fig.tight_layout();save(fig,'02_ranking_summary')
    h=f['training_highlights'];fig,axes=plt.subplots(1,2,figsize=(13,5))
    for ax,criterion,field,title in [(axes[0],'highest_VM_FPR','FPR','False alerts on normal data'),(axes[1],'lowest_udpplain','udpplain_recall','UDPplain detection Recall')]:
        rows=[r for r in h if r['criterion']==criterion]
        for k,group in enumerate(['train','validation']):
            vals=[r[group+'_'+field]*100 for r in rows];xx=np.arange(len(rows))+(k-.5)*.32;ax.bar(xx,vals,.3,label=group,color=colors[k])
            for x,v in zip(xx,vals):ax.text(x,v+1,f'{v:.3f}%',ha='center',fontsize=9)
        labels=[r['arm']+'\n'+r['job'].replace('fold_','f').replace('_seed_',' / s')+(' / VM' if r['held_block'] is None else ' / b'+str(r['held_block'])) for r in rows]
        ax.set(xticks=range(len(rows)),xticklabels=labels,ylim=(0,max(15 if field=='FPR' else 100,max(r['validation_'+field]*100 for r in rows))*1.16),ylabel='Rate (%)',title=title);ax.legend();ax.grid(axis='y')
    fig.suptitle('Full actual training rows vs problem validation contexts, using identical frozen cutoffs');fig.tight_layout();save(fig,'03_full_train')
    fig,axes=plt.subplots(1,2,figsize=(13,5.3))
    labels=[]
    for ax,metric,title in [(axes[0],'fpr','Normal false-positive rate'),(axes[1],'recall_mirai_udpplain','UDPplain detection Recall')]:
        rows=[next(r for r in ci if r['scope']=='conditional_held_block' and r['arm']==a and r['method']==m and r['metric']==metric) for a,m in [('binary','E1_RF'),('binary','E3_OR'),('multiclass','E1_RF'),('multiclass','E3_OR')]]
        for i,r in enumerate(rows):
            lo,hi=np.array(r['crossed_95_percentile'])*100;v=r['estimate']*100
            ax.hlines(i,lo,hi,color=colors[i//2],lw=3);ax.plot(v,i,'o',color=colors[i//2]);ax.text(.98,i-.16,f'{v:.3f} [{lo:.3f}, {hi:.3f}]',transform=ax.get_yaxis_transform(),ha='right',va='bottom',fontsize=8)
        ax.set(yticks=range(4),yticklabels=['Binary RF','Binary OR','RF11 RF','RF11 OR'],title=title,xlabel='Rate (%)',xlim=(0,.9) if metric=='fpr' else (85,100.5));ax.invert_yaxis();ax.grid(axis='x');ax.margins(y=.22)
    fig.suptitle('Exploratory 95% percentile intervals: crossed device / fold / seed weights\n7 validation devices, 9 folds, 3 seeds; conditional held blocks, not population coverage',fontsize=11);fig.tight_layout();save(fig,'04_uncertainty')
    print('Rendered four figures',flush=True)


if __name__=='__main__':main()
