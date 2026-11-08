from pathlib import Path
import os,sys,json
ROOT=Path(os.environ['ML1_PROJECT_ROOT']);OUT=ROOT/'results/rf_learning_curve_v16'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
a=[r for r in read('aggregate_summary.json') if r['family']!='baseline'];common=read('common_summary.json');costs=read('resource_summary.json');colors=['#478b73','#d58b48','#6a94bb'];labels=['2,000','5,000','10,000']
fig,ax=plt.subplots(figsize=(12,5));x=np.arange(3)
for j,r in enumerate(a):
    bars=ax.bar(x+(j-1)*.24,[100*r[k] for k in ('mean_device_FPR','maximum_device_FPR','maximum_block_FPR')],width=.23,color=colors[j],label=labels[j]);ax.bar_label(bars,fmt='%.2f',padding=3)
ax.set_xticks(x,['Mean device FPR','Worst device FPR','Worst rank-block FPR']);ax.set_ylabel('%');ax.set_ylim(0,max(b.get_height() for b in ax.patches)*1.22+.5);ax.legend(title='Attack cap per source file');ax.set_title('RF11 nested training-size trial | fold04 / seed44 | 20 directions per cap');fig.tight_layout();save(fig,'01_FPR')
fig,axes=plt.subplots(1,2,figsize=(16,6),sharey=True)
for ax,group,title in zip(axes,('fixed_raw_common','joint_effective_common'),('Frozen V10 comparison rows','Joint unseen masked-input rows, all three caps')):
    for j,family in enumerate(('mask_mih','mask_n5000','mask_n10000')):
        rr=[next(r for r in common if r['family']==family and r['subgroup']==group and r['class_id']==cls) for cls in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain')];v=[100*r['mean_device_recall'] if r['mean_device_recall'] is not None else 0 for r in rr];bars=ax.bar(np.arange(3)+(j-1)*.25,v,width=.24,color=colors[j],label=labels[j])
        for bar,r in zip(bars,rr):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,('N/A' if r['mean_device_recall'] is None else f"{100*r['mean_device_recall']:.1f}%")+'\nn='+str(r['source_rows_no_rotation_repeat']),ha='center',fontsize=8)
    ax.set_xticks(range(3),['TCP','UDP','UDPplain']);ax.set_ylim(0,124);ax.set_title(title)
axes[0].set_ylabel('Detection recall (%)');fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',ncol=3,title='Attack cap per source file');fig.text(.5,.015,'n = source rows without rotation repeats. Fixed rows may match larger training sets. Small joint support is not proof of stability.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.055,1,.88));save(fig,'02_common_recall')
fig,axes=plt.subplots(1,3,figsize=(15,5));keys=['median_fit_seconds','median_model_MiB','median_score_seconds_per_100k_rows'];titles=['Pipeline fit seconds (2k: historical)','Serialized model size (MiB)','Pipeline score seconds / 100k rows']
for ax,k,title in zip(axes,keys,titles):
    bars=ax.bar(labels,[r[k] for r in costs],color=colors);ax.bar_label(bars,fmt='%.2f',padding=3);ax.set_title(title);ax.set_ylim(0,max(r[k] for r in costs)*1.25+.01)
axes[0].patches[0].set_hatch('//');fig.suptitle('Measured costs | fresh score worker for every cap | same machine');fig.text(.5,.015,'2k fit time is from V10; 2k fit peak RAM unavailable. Fresh worker RAM measurements and exact scopes are in resource_summary.csv.',ha='center',fontsize=9);fig.tight_layout(rect=(0,.06,1,.93));save(fig,'03_resources');print('Rendered three figures.')
