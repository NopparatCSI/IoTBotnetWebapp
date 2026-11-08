from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_rotation_v6'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Samsung_SNH_1011_N_Webcam':'Samsung','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}


def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
def save(fig,name):
    d=OUT/'figures';d.mkdir(exist_ok=True)
    for ext in ('png','svg'):fig.savefig(d/(name+'.'+ext),dpi=160,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def main():
    rows=load('route_summary.json');sens=load('rotation_sensitivity.json');classes=load('class_metrics.json');choices=load('decisions.json');devices=sorted({r['evaluation_device'] for r in rows});colors=['#247395','#be713e']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.facecolor':'#f6f9fc','grid.alpha':.22})
    fig,axes=plt.subplots(2,2,figsize=(13.5,12),constrained_layout=True);cmap=plt.get_cmap('YlOrRd').copy();cmap.set_bad('#d5d9dd')
    for ax,(arm,family) in zip(axes.ravel(),[(a,f) for a in ('binary','multiclass') for f in ('baseline','weighted')]):
        data=np.full((5,5),np.nan)
        for r in rows:
            if (r['arm'],r['family'])==(arm,family):data[devices.index(r['evaluation_device']),devices.index(r['calibration_device'])]=r['FPR']*100
        im=ax.imshow(np.ma.masked_invalid(data),vmin=0,vmax=100,cmap=cmap,aspect='equal')
        for i,row in enumerate(data):
            for j,v in enumerate(row):
                label='N/A' if not np.isfinite(v) else f'{v:.3f}%' if v<1 else f'{v:.1f}%';ax.text(j,i,label,ha='center',va='center',fontsize=8,color='white' if np.isfinite(v) and v>60 else '#172b3a')
        ax.set(xticks=range(5),xticklabels=[SHORT[d] for d in devices],yticks=range(5),yticklabels=[SHORT[d] for d in devices],xlabel='Calibration device (benign only)',ylabel='Held evaluation device',title=('Binary' if arm=='binary' else 'RF11')+' / '+family);plt.setp(ax.get_xticklabels(),rotation=30,ha='right')
    fig.colorbar(im,ax=list(axes.ravel()),label='Held-device FPR (%)',shrink=.65);fig.suptitle('Fit3 / calibration1 / held1: all 20 valid directions, fold04 / seed44\nEvery cell uses its own correctly paired RF and cutoff; numbers are rounded',fontsize=12);save(fig,'01_transfer_matrix')
    fig,axes=plt.subplots(2,2,figsize=(14,9),constrained_layout=True)
    for i,arm in enumerate(['binary','multiclass']):
        for j,cls in enumerate(['gafgyt_tcp','gafgyt_udp']):
            ax=axes[i,j]
            for k,family in enumerate(['baseline','weighted']):
                rs=[next(r for r in sens if (r['arm'],r['family'],r['evaluation_device'])==(arm,family,d)) for d in devices];means=np.array([r[cls+'_mean_recall'] if r[cls+'_support']>=20 else np.nan for r in rs],dtype=float)*100;lo=np.array([r[cls+'_min_recall'] if r[cls+'_support']>=20 else np.nan for r in rs],dtype=float)*100;hi=np.array([r[cls+'_max_recall'] if r[cls+'_support']>=20 else np.nan for r in rs],dtype=float)*100
                ax.errorbar(np.arange(5)+(k-.5)*.2,means,yerr=np.array([means-lo,hi-means]),fmt='o',capsize=4,color=colors[k],label=family,alpha=.9)
            ax.set(xticks=range(5),xticklabels=[SHORT[d] for d in devices],ylim=(-2,102),ylabel='Common-unmatched Recall (%)',title=('Binary' if arm=='binary' else 'RF11')+' / '+cls.replace('gafgyt_','').upper());ax.grid(axis='y');plt.setp(ax.get_xticklabels(),rotation=25,ha='right')
            if (i,j)==(0,0):ax.legend(fontsize=8)
    fig.suptitle('Fixed common rows (support ≥20): mean and min–max over four calibration rotations\nRotations also change the three fit devices; these ranges are not confidence intervals',fontsize=12);save(fig,'02_recall_spread')
    cols=['device_FPR','block_FPR','macro_recall','class_recall','actual_unmatched_recall','common_unmatched_recall','type_F1','target_coverage','useful','eligible'];data=[];names=[]
    for arm in ('binary','multiclass'):
        for family,candidate in choices[arm]['candidates'].items():
            data.append([.5 if arm=='binary' and c=='type_F1' else float(candidate['eligible'] if c=='eligible' else candidate['guards'][c]) for c in cols]);names.append(('Binary' if arm=='binary' else 'RF11')+' / '+family)
    fig,ax=plt.subplots(figsize=(14,4.3));ax.imshow(data,cmap=ListedColormap(['#e3aaa2','#d5d9de','#9ec7ad']),vmin=0,vmax=1,aspect='auto')
    for i,row in enumerate(data):
        for j,v in enumerate(row):ax.text(j,i,'N/A' if v==.5 else 'yes' if v else 'no',ha='center',va='center',fontsize=9)
    ax.set(xticks=range(10),xticklabels=['Device FPR','Block FPR','Macro Recall','Class Recall','Actual unmatched','Common unmatched','Type F1','Held coverage','Useful','Eligible'],yticks=range(4),yticklabels=names,title='Quality gates across all 20 directions: structural validity does not imply model eligibility');plt.setp(ax.get_xticklabels(),rotation=30,ha='right');fig.tight_layout();save(fig,'03_selection')
    fig,axes=plt.subplots(1,3,figsize=(15,5.4),constrained_layout=True)
    for ax,cls in zip(axes,['gafgyt_tcp','gafgyt_udp','mirai_udpplain']):
        for i,d in enumerate(devices):
            rs=[r for r in classes if (r['arm'],r['family'],r['evaluation_device'],r['class_id'])==('binary','baseline',d,cls)];common=next(r['support'] for r in rs if r['subgroup']=='common_unmatched');actual=[r['support'] for r in rs if r['subgroup']=='unmatched']
            if not common:
                ax.text(i,2,'N/A',ha='center',fontsize=8);continue
            mean=np.mean(actual);ax.bar(i-.17,common,.3,color='#568e6b',label='Common fixed' if i==0 else None);ax.bar(i+.17,mean,.3,color='#719bb2',label='Actual mean' if i==0 else None);ax.errorbar(i+.17,mean,yerr=np.array([[mean-min(actual)],[max(actual)-mean]]),fmt='none',ecolor='#31576f',capsize=3)
        ax.axhline(20,ls='--',color='#a54245',label='Primary support 20');ax.set_yscale('log');ax.set(xticks=range(5),xticklabels=[SHORT[d] for d in devices],ylabel='Source row identities per held device',title=cls.replace('gafgyt_','Gafgyt ').replace('mirai_','Mirai '));ax.set_ylim(bottom=1);ax.grid(axis='y');plt.setp(ax.get_xticklabels(),rotation=30,ha='right')
    axes[0].legend(fontsize=8);fig.suptitle('Input-pattern support: fixed common cohort versus actual-fit3 unmatched range\nEach held source row counted once here; repeated rotations are not new independent incidents',fontsize=12);save(fig,'04_support');print('Rendered four rotation pilot figures',flush=True)


if __name__=='__main__':main()
