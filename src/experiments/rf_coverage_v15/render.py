from pathlib import Path
import os,sys,json
ROOT=Path(os.environ['ML1_PROJECT_ROOT']);OUT=ROOT/'results/rf_coverage_v15'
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
a=read('aggregate_summary.json');common=read('common_summary.json');samples=read('sampling_unique_sources.json')
fam=['baseline','mask_mih','mask_coverage'];labels=['Original 115','Mask / sqrt','Mask / coverage'];colors=['#6a94bb','#478b73','#d58b48']
fig,ax=plt.subplots(figsize=(12,5));x=np.arange(3)
for j,f in enumerate(fam):
    r=next(r for r in a if r['family']==f);v=[100*r['mean_device_FPR'],100*r['maximum_device_FPR'],100*r['maximum_block_FPR']]
    bars=ax.bar(x+(j-1)*.24,v,width=.23,color=colors[j],label=labels[j]);ax.bar_label(bars,fmt='%.2f',padding=3)
ax.set_xticks(x,['Mean held-device FPR','Worst device FPR','Worst rank-block FPR']);ax.set_ylabel('%');ax.set_ylim(0,max(p.get_height() for p in ax.patches)*1.18+.5);ax.legend();ax.set_title('RF11 training-row coverage trial | fold04 / seed44 | 20 directions');fig.tight_layout();save(fig,'01_FPR')
fig,axes=plt.subplots(1,2,figsize=(14,5),sharey=True)
for ax,group,title in zip(axes,('fixed_raw_common','joint_effective_common'),('Frozen V10 comparison rows','Joint unseen masked-input rows')):
    for j,f in enumerate(fam[1:]):
        rr=[next(r for r in common if r['family']==f and r['subgroup']==group and r['class_id']==c) for c in ('gafgyt_tcp','gafgyt_udp','mirai_udpplain')]
        v=[100*r['mean_device_recall'] if r['mean_device_recall'] is not None else 0 for r in rr];bars=ax.bar(np.arange(3)+(j-.5)*.36,v,width=.35,label=labels[j+1],color=colors[j+1])
        for bar,r in zip(bars,rr):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+1,('N/A' if r['mean_device_recall'] is None else f"{100*r['mean_device_recall']:.1f}%")+'\nn='+str(r['source_rows_no_rotation_repeat']),ha='center',fontsize=8)
    ax.set_xticks(range(3),['TCP','UDP','UDPplain']);ax.set_ylim(0,122);ax.set_title(title);ax.legend()
axes[0].set_ylabel('Detection recall (%)');fig.text(.5,.015,'n = source rows without rotation repeats. Fixed rows may now match training; low joint support is not evidence of stability.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.055,1,1));save(fig,'02_common_recall')
fig,ax=plt.subplots(figsize=(12,6));y=np.arange(len(samples));old=[r['old_patterns'] for r in samples];new=[r['new_patterns'] for r in samples]
ax.barh(y-.18,old,height=.34,label='Actual old sample',color=colors[1]);ax.barh(y+.18,new,height=.34,label='Coverage sample',color=colors[2])
for i,r in enumerate(samples):ax.text(new[i]+2,i+.18,str(new[i]),va='center',fontsize=9)
ax.set_yticks(y,[r['device_id'].split('_')[0]+' / '+r['class_id'].replace('gafgyt_','').upper() for r in samples]);ax.invert_yaxis();ax.set_xlim(0,max(new)*1.22);ax.set_xlabel('Distinct effective input patterns within each source file');ax.set_title('Same 2,000 rows per file | only missing-pattern representatives swapped in');ax.legend(loc='lower center',bbox_to_anchor=(.5,-.25),ncol=2);fig.tight_layout();save(fig,'03_sampling');print('Rendered 3 figures.')
