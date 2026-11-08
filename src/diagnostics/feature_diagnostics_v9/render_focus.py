"""Plot-only supplement: show FN-related HH_jit mean beside the FP/TN leader.

The original ranking's first two features are H/MI_dir means with identical
distributions in the displayed groups. Retain that rendering in plot_history,
then use the second panel for HH_jit_L0.1_mean, selected post hoc for readability.
No analytical rank, statistic or feature is changed.
"""
from pathlib import Path
import json,sys,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/feature_diagnostics_v9'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    history=OUT/'plot_history';history.mkdir(exist_ok=True)
    for ext in ('png','svg'):
        old=OUT/('02_reference_feature_ranges.'+ext);dst=history/old.name
        if dst.exists():raise FileExistsError('Preserve initial rendering')
        shutil.copyfile(old,dst)
    pr=json.loads((OUT/'feature_profiles.json').read_text(encoding='utf-8'));refs=json.loads((OUT/'reference_profiles.json').read_text(encoding='utf-8'))
    fig,axes=plt.subplots(2,2,figsize=(16,10));names=['MI_dir_L0.01_mean','HH_jit_L0.1_mean']
    for i,fit in enumerate(('fit_08','fit_05')):
        for j,name in enumerate(names):
            ax=axes[i,j];groups=[]
            for r in refs:
                if r['fit_id']!=fit or r['feature']!=name:continue
                label=r['group'].replace('fit_benign:','fit: ').replace('SimpleHome_XCS7_1003_WHT_Security_Camera','SimpleHome1003').replace('Samsung_SNH_1011_N_Webcam','Samsung').replace('Ecobee_Thermostat','Ecobee').replace('Danmini_Doorbell','Danmini')
                groups.append((label,r,'#63788a'))
            for group,color in [('FP','#d64a4a'),('TN','#347bbb'),('TCP_FN','#159879'),('UDP_FN','#bd871b')]:groups.append((group,next(r for r in pr if (r['fit_id'],r['arm'],r['family'],r['group'],r['feature'])==(fit,'multiclass','baseline',group,name)),color))
            for k,(_,r,color) in enumerate(groups):
                x=np.array([r['q10'],r['median'],r['q90']]);lo,med,hi=np.sign(x)*np.log10(1+np.abs(x));ax.plot([lo,hi],[k,k],color=color,lw=3);ax.scatter([med],[k],color=color,s=40,zorder=3)
            ax.set_yticks(range(len(groups)),[f"{label} (n={r['rows']}{', small' if r['rows']<20 else ''})" for label,r,_ in groups]);ax.invert_yaxis();ax.grid(alpha=.18)
            ax.set_xlabel('sign(value) * log10(1 + abs(value)); display only');ax.set_title(f"RF11 baseline / {'Danmini' if fit=='fit_08' else 'Ecobee'} -> Ennio\n{name}")
    fig.suptitle('FP/TN-leading feature and FN-related feature | dot = median; line = q10 to q90',fontsize=14)
    fig.text(.5,.015,'Features selected for descriptive display after inspection. No model input transformation; small FN cohorts are exploratory.',ha='center')
    fig.tight_layout(rect=(0,.05,1,.94))
    for ext in ('png','svg'):fig.savefig(OUT/('02_reference_feature_ranges.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig);print('Updated figure 02 to include HH_jit FN signal; initial figure retained in plot_history')

if __name__=='__main__':main()
