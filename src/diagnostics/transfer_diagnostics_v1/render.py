"""Isolated plotting runtime; never imported into the model/scoring process."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/threshold_transfer_diagnostics_v1'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Philips_B120N10_Baby_Monitor':'Philips',
       'Provision_PT_737E_Security_Camera':'Provision737','Provision_PT_838_Security_Camera':'Provision838','Samsung_SNH_1011_N_Webcam':'Samsung',
       'SimpleHome_XCS7_1002_WHT_Security_Camera':'SimpleHome1002','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    folder=OUT/'figures';folder.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(folder/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    rows=load('pair_diagnostics.json');flat=load('pair_summary.json');examples=load('illustrative_cases.json')
    cases=[next(r for r in rows if r['source_folder']==e['source_folder']) for e in examples]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.2})
    pairs=sorted({(r['fold_id'],r['calibration_device'],r['evaluation_device']) for r in rows});columns=[('binary','baseline'),('binary','weighted'),('multiclass','baseline'),('multiclass','weighted')]
    data=np.array([[next(r['target_FPR']*100 for r in flat if (r['fold_id'],r['calibration_device'],r['evaluation_device'])==p and (r['arm'],r['family'])==c) for c in columns] for p in pairs])
    fig,ax=plt.subplots(figsize=(11,9));im=ax.imshow(data,cmap='YlOrRd',vmin=0,vmax=100,aspect='auto')
    for i,row in enumerate(data):
        for j,v in enumerate(row):ax.text(j,i,f'{v:.3f}%',ha='center',va='center',color='white' if v>60 else '#172b3a',fontweight='bold' if v>1.2 else 'normal')
    ax.set(xticks=range(4),xticklabels=['Binary baseline','Binary weighted','RF11 baseline','RF11 weighted'],yticks=range(len(pairs)),yticklabels=[p[0].replace('fold_','F')+' / '+SHORT[p[1]]+' → '+SHORT[p[2]] for p in pairs],title='Same-model threshold transfer: target benign FPR\nSource benign budget passed in all 300 blocks; bold = target device FPR > 1.2%')
    fig.colorbar(im,ax=ax,label='Target FPR (%)',shrink=.7);fig.tight_layout();save(fig,'01_pair_transfer')
    fig,axes=plt.subplots(1,2,figsize=(13,5.2))
    for ax,arm in zip(axes,['binary','multiclass']):
        r=next(r for r in cases if r['arm']==arm and r['family']=='baseline');source=ROOT/r['source_folder']
        with np.load(source/'held_scores.npz',allow_pickle=False) as held,np.load(source/'calibration_scores.npz',allow_pickle=False) as cal:
            curves=[('Source benign',cal['rf_score'],'#368b6b'),('Target benign',held['rf_score'][held['classes']==0],'#176b96'),
                    ('Target unmatched TCP (n=85)',held['rf_score'][(held['classes']==4)&~held['matched']],'#bd662c'),
                    ('Target unmatched UDP (n=103)',held['rf_score'][(held['classes']==5)&~held['matched']],'#8455a0')]
            for label,values,color in curves:
                x,n=np.unique(values,return_counts=True);y=np.cumsum(n)/len(values);ax.step(np.r_[x[0],x],np.r_[0.,y],where='post',label=label,color=color,lw=1.7)
        ax.axvline(r['source_cutoff'],ls='--',color='#ac3a41',label=f"Source cutoff {r['source_cutoff']:.3f}")
        ax.axvline(r['target_benign_oracle_cutoff'],ls=':',color='#24303b',label=f"Target oracle {r['target_benign_oracle_cutoff']:.3f}")
        ax.set(xlim=(-.015,1.015),ylim=(-.015,1.025),xlabel='RF attack score (not calibrated probability)',ylabel='Fraction of rows with score ≤ x',title=('Binary' if arm=='binary' else 'RF11')+' baseline: Danmini → Philips / F05');ax.legend(fontsize=8,loc='lower right');ax.grid()
    fig.suptitle('Source / target benign shift and the low-score unmatched attack groups\nOracle uses target benign data for diagnosis; no threshold was adopted',fontsize=12);fig.tight_layout();save(fig,'02_score_distributions')
    fig,axes=plt.subplots(1,2,figsize=(13,5.2))
    for ax,arm in zip(axes,['binary','multiclass']):
        rlist=[r for r in cases if r['arm']==arm];groups=[(r,c) for r in rlist for c in ('gafgyt_tcp','gafgyt_udp')];xx=np.arange(4)
        for i,(variant,label,color) in enumerate([('frozen','Source cutoff','#176b96'),('oracle','Target-benign oracle','#ca7641')]):
            vals=[r['target_unmatched_'+variant]['per_class'][c]['alert_rate']*100 for r,c in groups];bars=ax.bar(xx+(i-.5)*.34,vals,.32,color=color,label=label)
            for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,v+.8,f'{v:.2f}',ha='center',va='bottom',fontsize=8)
        ax.set(xticks=xx,xticklabels=[r['family']+'\n'+('TCP / n=85' if c=='gafgyt_tcp' else 'UDP / n=103') for r,c in groups],ylim=(0,120),ylabel='Unmatched attack detection Recall (%)',title=('Binary' if arm=='binary' else 'RF11')+' / Philips / F05');ax.legend(fontsize=8);ax.grid(axis='y')
    fig.suptitle('Reducing false alarms by raising the cutoff loses unmatched TCP / UDP\nThese are diagnostic, reused-target-data outcomes; not a new holdout result',fontsize=12);fig.tight_layout();save(fig,'03_novel_tradeoff');print('Rendered three diagnostic figures',flush=True)


if __name__=='__main__':main()
