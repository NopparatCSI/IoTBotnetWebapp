from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/feature_diagnostics_v9'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=150,bbox_inches='tight');fig.savefig(OUT/(name+'.svg'),bbox_inches='tight');plt.close(fig)
def signedlog(v):return np.sign(v)*np.log10(1+np.abs(v))
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.15})
rank=read('baseline_feature_ranking.json');cs=read('feature_contrasts.json');pr=read('feature_profiles.json');refs=read('reference_profiles.json');counts=read('cohort_counts.json')
families=['baseline','weighted','leaf5','leaf20'];pres=['MI_dir','H','HH','HH_jit','HpHp'];features=[r['feature'] for r in rank[:12]]
cases=[(fit,arm,f) for fit in ('fit_08','fit_05') for arm in ('binary','multiclass') for f in families]
matrix=[];labels=[]
for fit,arm,family in cases:
    rows=[r for r in cs if (r['fit_id'],r['arm'],r['family'],r['contrast'])==(fit,arm,family,'FP_vs_TN')]
    matrix.append([next(r['cliff_delta'] for r in rows if r['feature']==name) for name in features])
    labels.append(f"{'Danmini' if fit=='fit_08' else 'Ecobee'} / {'Binary' if arm=='binary' else 'RF11'} / {family}")
fig,ax=plt.subplots(figsize=(15,8));im=ax.imshow(matrix,cmap='RdBu_r',vmin=-1,vmax=1,aspect='auto');ax.grid(False)
ax.set_xticks(np.arange(len(features)),features,rotation=43,ha='right');ax.set_yticks(np.arange(len(cases)),labels)
fig.colorbar(im,ax=ax,label='Cliff delta: positive = FP has larger feature values')
ax.set_title('FP vs correctly accepted benign | top 12 features ranked on four baseline cases',pad=16)
fig.text(.5,.015,'Descriptive association, not model importance or causality. Same Ennio rows recur; fold04 / seed44 only.',ha='center')
fig.tight_layout(rect=(0,.05,1,1));save(fig,'01_FP_TN_feature_effects')

fig,axes=plt.subplots(2,2,figsize=(16,10))
for i,fit in enumerate(('fit_08','fit_05')):
    for j,name in enumerate(features[:2]):
        ax=axes[i,j];reference=[r for r in refs if r['fit_id']==fit and r['feature']==name]
        groups=[]
        for r in reference:
            label=r['group'].replace('fit_benign:','fit: ').replace('SimpleHome_XCS7_1003_WHT_Security_Camera','SimpleHome1003').replace('Samsung_SNH_1011_N_Webcam','Samsung').replace('Ecobee_Thermostat','Ecobee').replace('Danmini_Doorbell','Danmini')
            groups.append((label,r,'#63788a'))
        for group in ('FP','TN','TCP_FN','UDP_FN'):
            r=next(r for r in pr if (r['fit_id'],r['arm'],r['family'],r['group'],r['feature'])==(fit,'multiclass','baseline',group,name))
            groups.append((group,r,{'FP':'#d64a4a','TN':'#347bbb','TCP_FN':'#159879','UDP_FN':'#bd871b'}[group]))
        for k,(label,r,color) in enumerate(groups):
            if not r['rows']:continue
            lo,med,hi=signedlog(np.array([r['q10'],r['median'],r['q90']]))
            ax.plot([lo,hi],[k,k],color=color,lw=3,alpha=.75);ax.scatter([med],[k],color=color,s=45,zorder=3)
        ax.set_yticks(range(len(groups)),[f"{label} (n={r['rows']}{', small' if r['rows']<20 else ''})" for label,r,col in groups]);ax.invert_yaxis()
        ax.set_xlabel('sign(value) * log10(1 + abs(value)); display only')
        ax.set_title(f"RF11 baseline / {'Danmini' if fit=='fit_08' else 'Ecobee'} -> Ennio\n{name}")
fig.suptitle('Feature ranges: dot = median; line = q10 to q90; fit reference uses actual sampled RF benign rows',fontsize=13)
fig.text(.5,.01,'Features selected by FP/TN effect ranking. Small FN cohorts are exploratory. All original feature values and models remain unchanged.',ha='center')
fig.tight_layout(rect=(0,.045,1,.94));save(fig,'02_reference_feature_ranges')

fig,axes=plt.subplots(2,2,figsize=(13,8),sharey=True)
for i,arm in enumerate(('binary','multiclass')):
    for j,fit in enumerate(('fit_08','fit_05')):
        ax=axes[i,j];x=np.arange(5)
        for offset,group,color in [(-.18,'FP','#d64a4a'),(.18,'TN','#347bbb')]:
            rows=[r for r in pr if (r['fit_id'],r['arm'],r['family'],r['group'])==(fit,arm,'baseline',group)]
            values=[100*np.mean([r['outside_fit_01_99_envelope'] for r in rows if r['prefix']==p]) for p in pres]
            ax.bar(x+offset,values,width=.35,color=color,label=group)
        ax.set_xticks(x,pres);ax.set_ylim(0,105);ax.set_ylabel('Outside envelope, mean per feature (%)')
        ax.set_title(f"{'Binary' if arm=='binary' else 'RF11'} / {'Danmini' if fit=='fit_08' else 'Ecobee'} -> Ennio");ax.legend()
fig.suptitle('Benign empirical coverage: envelope spans q01/q99 of each of the three RF fit devices',fontsize=13)
fig.text(.5,.015,'Outside a sampled benign envelope is descriptive; it does not prove out-of-distribution data or explain a model decision.',ha='center')
fig.tight_layout(rect=(0,.05,1,.95));save(fig,'03_fit_benign_coverage')
print('Rendered 3 PNG / 3 SVG figures')
