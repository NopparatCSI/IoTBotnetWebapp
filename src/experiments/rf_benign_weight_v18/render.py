from pathlib import Path
import os,sys,json
ROOT=Path(os.environ['ML1_PROJECT_ROOT']);OUT=ROOT/'results/rf_benign_weight_v18';sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig)
families=['mask_mih','mask_n10000','mask_benign2'];labels=['2k current','10k control','10k benign x2'];colors=['#478b73','#6a94bb','#d58b48'];a=[next(q for q in read('aggregate_summary.json') if q['family']==f) for f in families];common=read('common_summary.json')
fig,ax=plt.subplots(figsize=(12,5));x=np.arange(3)
for j,r in enumerate(a):
    bars=ax.bar(x+(j-1)*.24,[100*r[k] for k in ('mean_device_FPR','maximum_device_FPR','maximum_block_FPR')],width=.23,color=colors[j],label=labels[j]);ax.bar_label(bars,fmt='%.2f',padding=3)
ax.set_xticks(x,['Mean device FPR','Worst device FPR','Worst rank-block FPR']);ax.set_ylabel('%');ax.set_ylim(0,max(b.get_height() for b in ax.patches)*1.22+.3);ax.legend();ax.set_title('Benign weight x2 | same 10k rows | fold04 / seed44 | 20 directions');fig.tight_layout();save(fig,'01_FPR')
fig,axes=plt.subplots(1,2,figsize=(12,5))
for ax,key,title in zip(axes,('FP','FN'),('Benign false alerts (FP)','Missed attack alerts (FN)')):
    bars=ax.bar(labels,[r[key] for r in a],color=colors);ax.bar_label(bars,fmt='%d',padding=3);ax.set_ylim(0,max(r[key] for r in a)*1.25+1);ax.set_title(title);ax.set_ylabel('Sum across directions (rows repeated)')
fig.tight_layout();save(fig,'02_FP_FN')
fig,axes=plt.subplots(1,2,figsize=(16,6),sharey=True)
for ax,group,title in zip(axes,('fixed_raw_common','joint_effective_common'),('Frozen V10 comparison rows','Joint unseen masked-input rows')):
    for j,family in enumerate(families):
        rr=[next(r for r in common if r['family']==family and r['subgroup']==group and r['class_id']==c) for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain')];bars=ax.bar(np.arange(3)+(j-1)*.25,[100*r['mean_device_recall'] if r['mean_device_recall'] is not None else 0 for r in rr],width=.24,color=colors[j],label=labels[j])
        for bar,r in zip(bars,rr):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,'N/A' if r['mean_device_recall'] is None else f"{100*r['mean_device_recall']:.1f}%",ha='center',fontsize=8)
    ax.set_xticks(range(3),[label+'\nn='+format(next(r['source_rows_no_rotation_repeat'] for r in common if r['family']=='mask_mih' and r['subgroup']==group and r['class_id']==c),',') for label,c in zip(('TCP','UDP','UDPplain'),('gafgyt_tcp','gafgyt_udp','mirai_udpplain'))]);ax.set_ylim(0,123);ax.set_title(title)
axes[0].set_ylabel('Detection recall (%)');fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',ncol=3);fig.text(.5,.015,'Shared frozen cohorts; n excludes rotation repeats. Fixed rows may already match 10k training inputs.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.055,1,.9));save(fig,'03_common_recall');print('Rendered three figures.')
