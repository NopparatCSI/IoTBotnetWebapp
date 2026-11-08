from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_group_mask_v10'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=155,bbox_inches='tight')
    plt.close(fig)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
agg=read('aggregate_summary.json');common=read('common_summary.json');paired=read('paired_changes.json');colors={'baseline':'#4082bc','mask_mih':'#e48c38'}
fig,axes=plt.subplots(1,2,figsize=(12,5))
for i,arm in enumerate(('binary','multiclass')):
    ax=axes[i];x=np.arange(3)
    for delta,family in [(-.18,'baseline'),(.18,'mask_mih')]:
        r=next(r for r in agg if (r['arm'],r['family'])==(arm,family));values=[r['mean_device_FPR']*100,r['maximum_device_FPR']*100,r['maximum_block_FPR']*100];bars=ax.bar(x+delta,values,width=.35,color=colors[family],label=family)
        ax.bar_label(bars,fmt='%.2f',fontsize=9,padding=3)
    ax.set_xticks(x,['Mean held','Worst device','Worst block']);ax.set_ylabel('False-positive rate (%)');ax.set_title('Binary' if arm=='binary' else 'RF11');ax.legend();ax.set_ylim(0,max(b.get_height() for b in ax.patches)*1.17+.5)
fig.suptitle('Masking MI_dir/H: false alarms | fold04 / seed44 | 20 directions per arm',fontsize=13);fig.tight_layout(rect=(0,0,1,.94));save(fig,'01_FPR')

fig,axes=plt.subplots(1,2,figsize=(12,5),sharey=True)
for i,arm in enumerate(('binary','multiclass')):
    ax=axes[i];targets=['gafgyt_tcp','gafgyt_udp','mirai_udpplain'];x=np.arange(3)
    for delta,family in [(-.18,'baseline'),(.18,'mask_mih')]:
        values=[next(r['mean_device_recall'] for r in common if (r['arm'],r['family'],r['class_id'])==(arm,family,c))*100 for c in targets];bars=ax.bar(x+delta,values,width=.35,color=colors[family],label=family);ax.bar_label(bars,fmt='%.1f',padding=3)
    ax.set_xticks(x,['TCP','UDP','UDPplain']);ax.set_ylim(0,110);ax.set_ylabel('Common-unmatched recall (%)');ax.set_title('Binary' if arm=='binary' else 'RF11');ax.legend()
fig.suptitle('Fixed original 115-feature common-unmatched cohort | equal held-device averages',fontsize=13);fig.text(.5,.01,'Unmatched before masking does not guarantee unmatched in the masked model input.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,.94));save(fig,'02_common_recall')

fig,axes=plt.subplots(1,2,figsize=(12,5))
for i,arm in enumerate(('binary','multiclass')):
    ax=axes[i];rs=[r for r in paired if r['arm']==arm];ax.scatter([r['FP_change'] for r in rs],[r['FN_change'] for r in rs],s=50,color='#598b72',alpha=.8)
    ax.axhline(0,color='#555',lw=1);ax.axvline(0,color='#555',lw=1);ax.set_xlabel('FP change vs baseline');ax.set_ylabel('FN change vs baseline');ax.set_title('Binary' if arm=='binary' else 'RF11')
fig.suptitle('Per-direction tradeoff: each dot re-evaluates one held / calibration pair',fontsize=13);fig.text(.5,.01,'20 correlated directions per arm; lower FP and FN are preferable. These are not independent incidents.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,.94));save(fig,'03_FP_FN_changes')

col=read('training_pattern_collisions.json');fig,axes=plt.subplots(1,2,figsize=(14,5));x=np.arange(10)
for delta,representation in [(-.18,'original'),(.18,'masked')]:
    rr=sorted([r for r in col if r['arm']=='multiclass' and r['representation']==representation],key=lambda r:r['fit_id']);axes[0].bar(x+delta,[r['unique_patterns'] for r in rr],width=.35,label=representation)
    axes[1].bar(x+delta,[r['conflicting_label_patterns'] for r in rr],width=.35,label=representation)
for ax,title in zip(axes,['Unique training input patterns','Training patterns with multiple class labels']):ax.set_xticks(x,[f'{i:02d}' for i in x]);ax.set_xlabel('Fit set');ax.set_title(title);ax.legend()
fig.suptitle('Information retained after masking 30 columns | descriptive, no rows removed',fontsize=13);fig.tight_layout(rect=(0,0,1,.94));save(fig,'04_masked_patterns')
print('Rendered 4 PNG and 4 SVG figures')
