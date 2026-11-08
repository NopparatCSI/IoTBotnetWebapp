from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/coverage_diagnostics_v14'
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
a=read('class_summary.json');files=read('file_coverage.json');classes=[r['class_id'] for r in a if r['space']=='masked85'];y=np.arange(len(classes))
fig,axes=plt.subplots(1,2,figsize=(15,7.2),sharey=True)
for ax,field,title in zip(axes,('pattern_coverage','remaining_row_coverage'),('Distinct source-file patterns represented in actual sample','Remaining rows with an exact pattern match to actual sample')):
    for j,space in enumerate(('original115','masked85')):
        values=[100*next(r[field] for r in a if r['space']==space and r['class_id']==c) for c in classes]
        bars=ax.barh(y+(j-.5)*.36,values,height=.34,label='Original 115' if j==0 else 'After mask (85 active)',color='#6a94bb' if j==0 else '#478b73');ax.bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
    ax.set_yticks(y,classes);ax.set_xlim(0,114);ax.set_xlabel('% (source-file counts pooled within class)');ax.set_title(title,fontsize=11);ax.legend(loc='lower right',fontsize=9)
axes[0].invert_yaxis();fig.suptitle('Current RF11 training coverage | fold04 / seed44 | 5 outer-train devices',fontsize=14)
fig.text(.5,.015,'Exact float32 input equality only. These are coverage rates, not recall or model accuracy. No held/test data or retraining.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.04,1,.95));save(fig,'01_class_coverage')
rr=[r for r in files if r['space']=='masked85' and r['class_id'] in ('gafgyt_tcp','gafgyt_udp')]
fig,ax=plt.subplots(figsize=(13,6.7));y=np.arange(len(rr));actual=[r['selected_patterns'] for r in rr];missing=[r['missing_patterns'] for r in rr]
ax.barh(y,actual,label='Represented in actual sample',color='#478b73');ax.barh(y,missing,left=actual,label='Not represented',color='#d69663')
for i,r in enumerate(rr):
    ax.text(r['pool_patterns']+3,i,f"{r['selected_patterns']:,} / {r['pool_patterns']:,}",va='center',fontsize=9)
ax.set_yticks(y,[r['device_id'].split('_')[0]+' / '+r['class_id'].replace('gafgyt_','').upper() for r in rr]);ax.invert_yaxis();ax.set_xlim(0,max(r['pool_patterns'] for r in rr)*1.25);ax.set_xlabel('Distinct masked-input patterns, separately within each labelled source file');ax.set_title('TCP / UDP actual sample coverage | label = represented / all available patterns');ax.legend(loc='lower right')
fig.text(.5,.015,'Current budget is 2,000 rows per file. Filling pattern gaps does not guarantee improved recall or false-positive rates.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.045,1,1));save(fig,'02_tcp_udp_patterns');print('Rendered 2 coverage figures.')
