from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/fit_device_comparison_v1'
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
    classes=load('class_comparison.json');groups=load('group_summary.json');summary=load('class_summary.json')
    colors=['#276f94','#82b6c8','#c17a42','#6c9260']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.25})
    fig,axes=plt.subplots(2,2,figsize=(11,9.5))
    for i,arm in enumerate(['binary','multiclass']):
        for j,cls in enumerate(['gafgyt_tcp','gafgyt_udp']):
            ax=axes[i,j]
            for family,color,marker in [('baseline',colors[0],'o'),('weighted',colors[2],'^')]:
                rs=[r for r in classes if (r['arm'],r['class_id'],r['cohort'],r['family'])==(arm,cls,'common_unmatched',family) and r['supported']]
                ax.scatter([r['auc_fit2'] for r in rs],[r['auc_fit3'] for r in rs],c=color,marker=marker,s=45,alpha=.8,edgecolors='white',label=family)
            ax.plot([0,1],[0,1],ls='--',color='#72808b',lw=1,label='Equal AUC');ax.set(xlim=(-.01,1.025),ylim=(-.01,1.025),xlabel='AUC with 2 fit devices',ylabel='AUC with 3 fit devices',title=('Binary' if arm=='binary' else 'RF11')+' / '+cls.replace('gafgyt_','Gafgyt ').upper());ax.grid()
            if (i,j)==(0,0):ax.legend(fontsize=8,loc='lower right')
    fig.suptitle('Fixed common-unmatched rows: points above the diagonal favor fit3\nSame held device / benign reference / RF configuration; seed44 only',fontsize=12);fig.tight_layout();save(fig,'01_common_AUC')
    order=[(a,f) for a in ('binary','multiclass') for f in ('baseline','weighted')];rows=[next(r for r in groups if (r['arm'],r['family'])==t) for t in order];labels=[('Binary' if a=='binary' else 'RF11')+'\n'+f for a,f in order]
    variants=[('source_one','2','Fit2 / source'),('source_one','3','Fit3 / source'),('target_benign_oracle','2','Fit2 / target oracle'),('target_benign_oracle','3','Fit3 / target oracle')]
    fig,axes=plt.subplots(1,2,figsize=(14,5.8));handles=[]
    for ax,field,title in [(axes[0],'fpr','Equal-device mean false positive rate'),(axes[1],'FN','Missed attack row evaluations')]:
        for k,(policy,n,label) in enumerate(variants):
            vals=[r[f'{policy}_{field}_fit{n}']*(100 if field=='fpr' else 1) for r in rows];xx=np.arange(4)+(k-1.5)*.2;bars=ax.bar(xx,vals,.19,color=colors[k],label=label)
            for b,v in zip(bars,vals):
                ax.text(b.get_x()+b.get_width()/2,v+(0.15 if field=='fpr' else 0),f'{v:.2f}' if field=='fpr' else f'{v:,.0f}',ha='center',va='bottom',fontsize=7,rotation=90)
        ax.set(xticks=range(4),xticklabels=labels,title=title,ylabel='Rate (%)' if field=='fpr' else 'Repeated row evaluations');ax.grid(axis='y')
        if field=='FN':ax.set_yscale('log');ax.set_ylim(500,1_200_000)
        else:ax.set_ylim(0,30);handles,legendlabels=ax.get_legend_handles_labels()
    fig.legend(handles,legendlabels,ncol=4,loc='lower center',bbox_to_anchor=(.5,-.01),fontsize=9)
    fig.suptitle('Same-row operating point comparison: source calibration versus diagnostic target-benign budget\nOracle reuses held benign data and is not a deployable or independent-test result',fontsize=12);fig.tight_layout(rect=(0,.06,1,.94));save(fig,'02_operating_points')
    fig,axes=plt.subplots(1,2,figsize=(14,5.7));xgroups=[(f,c) for f in ('baseline','weighted') for c in ('gafgyt_tcp','gafgyt_udp')]
    for ax,arm in zip(axes,['binary','multiclass']):
        for k,(policy,n,label) in enumerate(variants):
            vals=[next(r[f'{policy}_recall_fit{n}'] for r in summary if (r['arm'],r['family'],r['cohort'],r['class_id'])==(arm,f,'common_unmatched',c))*100 for f,c in xgroups]
            ax.bar(np.arange(4)+(k-1.5)*.2,vals,.19,color=colors[k],label=label)
        ax.set(xticks=range(4),xticklabels=[f+'\n'+c.replace('gafgyt_','').upper() for f,c in xgroups],ylim=(0,100),ylabel='Equal-device common-unmatched Recall (%)',title='Binary' if arm=='binary' else 'RF11');ax.grid(axis='y')
    handles,legendlabels=axes[0].get_legend_handles_labels();fig.legend(handles,legendlabels,ncol=4,loc='lower center',bbox_to_anchor=(.5,-.01),fontsize=9)
    fig.suptitle('More fit devices help, but low-FPR Recall of fixed unmatched TCP / UDP remains limited\nSource uses the same calibration rows; oracle uses the same 1% per-block budget, not identical realized FPR',fontsize=11);fig.tight_layout(rect=(0,.06,1,.94));save(fig,'03_common_recall');print('Rendered three paired comparison figures',flush=True)


if __name__=='__main__':main()
