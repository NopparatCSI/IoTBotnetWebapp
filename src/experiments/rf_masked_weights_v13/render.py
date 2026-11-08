from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf_masked_weights_v13'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
FAM=['baseline','mask_mih','mask_weighted'];LABEL={'baseline':'Original 115','mask_mih':'Mask / sqrt','mask_weighted':'Mask / weighted'};COL={'baseline':'#4588be','mask_mih':'#459376','mask_weighted':'#df8a32'}
a=read('aggregate_summary.json');c=read('common_summary.json');paired=read('paired_changes.json');classes=read('class_metrics.json');d=read('decisions.json')
fig,ax=plt.subplots(figsize=(12,5));x=np.arange(3)
for j,f in enumerate(FAM):
    r=next(r for r in a if r['family']==f);values=[100*r['mean_device_FPR'],100*r['maximum_device_FPR'],100*r['maximum_block_FPR']];bars=ax.bar(x+(j-1)*.24,values,width=.23,color=COL[f],label=LABEL[f]);ax.bar_label(bars,fmt='%.2f',padding=3,fontsize=10)
ax.set_xticks(x,['Mean held-device FPR','Worst device FPR','Worst block FPR']);ax.set_ylabel('%');ax.legend();ax.set_ylim(0,max(p.get_height() for p in ax.patches)*1.18+.5);ax.set_title('RF11 masked-pattern weighting experiment | fold04 / seed44 | 20 directions per family');fig.tight_layout();save(fig,'01_FPR')

fig,axes=plt.subplots(1,2,figsize=(14,5),sharey=True)
for ax,group in zip(axes,('common_unmatched','effective_common_unmatched')):
    for j,f in enumerate(FAM):
        values=[100*next(r['mean_device_recall'] for r in c if (r['family'],r['subgroup'],r['class_id'])==(f,group,cls)) for cls in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain')];bars=ax.bar(x+(j-1)*.24,values,width=.23,color=COL[f],label=LABEL[f]);ax.bar_label(bars,fmt='%.1f',padding=3,fontsize=9)
    ax.set_xticks(x,['TCP','UDP','UDPplain']);ax.set_ylim(0,112);ax.set_ylabel('Recall (%)');ax.legend();ax.set_title('Original 115-feature cohort' if group=='common_unmatched' else 'Fixed cohort still unmatched after mask')
fig.suptitle('Equal held-device mean recall | identical rows compared within each panel',fontsize=14);fig.text(.5,.01,'Effective cohort is defined by the mask projection and applied to all score families for comparison.',ha='center');fig.tight_layout(rect=(0,.05,1,.94));save(fig,'02_common_recall')

rr=[r for r in paired if r['reference_family']=='mask_mih'];fig,axes=plt.subplots(1,2,figsize=(13,5))
axes[0].scatter([r['FP_change'] for r in rr],[r['FN_change'] for r in rr],color=COL['mask_weighted'],s=50,alpha=.8);axes[0].set_xlabel('FP change vs current mask / sqrt');axes[0].set_ylabel('FN change vs current mask / sqrt');axes[0].set_title('Per-route detection tradeoff')
ud=[]
for r in rr:
    selected=lambda q:all(q[k]==r[k] for k in ('fit_id','calibration_device','evaluation_device')) and q['subgroup']=='common_unmatched' and q['class_id']=='gafgyt_udp'
    new=next(q for q in classes if q['family']=='mask_weighted' and selected(q));old=next(q for q in classes if q['family']=='mask_mih' and selected(q));ud.append(100*(new['recall']-old['recall']))
axes[1].scatter([r['FPR_change_pp'] for r in rr],ud,color=COL['mask_weighted'],s=50,alpha=.8);axes[1].set_xlabel('FPR change (percentage points)');axes[1].set_ylabel('Original common UDP recall change (pp)');axes[1].set_title('Per-route false alarms vs UDP recall')
for ax in axes:ax.axhline(0,color='#555',lw=1);ax.axvline(0,color='#555',lw=1)
fig.suptitle('Mask / weighted minus Mask / sqrt | 20 correlated directions',fontsize=14);fig.text(.5,.01,'Each dot repeats evaluation of one held/calibration pair. Counts are not independent incidents.',ha='center');fig.tight_layout(rect=(0,.05,1,.93));save(fig,'03_paired_changes')

guards=['device_FPR','block_FPR','macro_recall','class_recall','actual_unmatched_recall','common_unmatched_recall','type_F1','target_coverage','useful'];fig,axes=plt.subplots(2,1,figsize=(14,7),gridspec_kw={'height_ratios':[3,1]});cmap=ListedColormap(['#df9c9c','#8fc4ac'])
matrix=np.array([[d['original_quality_assessments'][f]['guards'][g] for g in guards] for f in FAM],int);axes[0].imshow(matrix,cmap=cmap,vmin=0,vmax=1,aspect='auto');axes[0].set_yticks(range(3),[LABEL[f] for f in FAM]);axes[0].set_xticks(range(9),guards,rotation=25,ha='right');axes[0].set_title('Original quality guards relative to Original 115 | green = pass, red = fail');axes[0].grid(False)
for i in range(3):
    for j in range(9):axes[0].text(j,i,'PASS' if matrix[i,j] else 'FAIL',ha='center',va='center',fontsize=9)
current=next(r for r in a if r['family']=='mask_mih');new=next(r for r in a if r['family']=='mask_weighted');rel=d['relative_to_current_mask']['guards'];pg=['macro_recall','class_recall','actual_unmatched_recall','common_unmatched_recall','type_F1','target_coverage','useful','worst_device_no_worse','worst_block_no_worse'];pv=[rel[g] for g in pg[:7]]+[new['maximum_device_FPR']<=current['maximum_device_FPR']+1e-12,new['maximum_block_FPR']<=current['maximum_block_FPR']+1e-12]
axes[1].imshow([pv],cmap=cmap,vmin=0,vmax=1,aspect='auto');axes[1].set_yticks([0],['Mask / weighted']);axes[1].set_xticks(range(9),pg,rotation=25,ha='right');axes[1].set_title('Additional preservation versus current Mask / sqrt');axes[1].grid(False)
for j,v in enumerate(pv):axes[1].text(j,0,'PASS' if v else 'FAIL',ha='center',va='center',fontsize=9)
fig.tight_layout();save(fig,'04_guards');print('Rendered 4 PNG and 4 SVG figures')
