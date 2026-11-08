from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/rf11_transfer_v11'
sys.path.insert(0,str(ROOT/'results/development_diagnostics_v1/_plot_dependencies'))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def read(name):return json.loads((OUT/name).read_text(encoding='utf-8'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=150,bbox_inches='tight')
    plt.close(fig)
SHORT={'Danmini_Doorbell':'Danmini','Ecobee_Thermostat':'Ecobee','Ennio_Doorbell':'Ennio','Samsung_SNH_1011_N_Webcam':'Samsung','SimpleHome_XCS7_1003_WHT_Security_Camera':'SimpleHome1003'}
def label(r):return SHORT[r['calibration_device']]+' -> '+SHORT[r['evaluation_device']]
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.18})
FOCUS=[('Danmini_Doorbell','Samsung_SNH_1011_N_Webcam'),('Danmini_Doorbell','SimpleHome_XCS7_1003_WHT_Security_Camera'),('SimpleHome_XCS7_1003_WHT_Security_Camera','Danmini_Doorbell'),('SimpleHome_XCS7_1003_WHT_Security_Camera','Ecobee_Thermostat')]
curves=read('plot_curves.json');bounds=read('threshold_bounds.json');summary=read('policy_summary.json');colors={'source benign':'#347abb','target benign':'#ce4949','common TCP':'#168b70','common UDP':'#b98014'}
fig,axes=plt.subplots(4,2,figsize=(13,15),sharex=True,sharey=True)
for i,pair in enumerate(FOCUS):
    for j,family in enumerate(('baseline','mask_mih')):
        ax=axes[i,j];r=next(r for r in bounds if (r['calibration_device'],r['evaluation_device'])==pair and r['family']==family)
        for c in curves:
            if c['family']==family and (c['calibration_device'],c['evaluation_device'])==pair:ax.step(c['scores'],c['CDF'],where='post',color=colors[c['group']],label=c['group'],lw=1.4)
        ax.axvline(r['source_threshold'],color='#222',ls='--',label='Source cutoff');ax.axvline(r['target_gate_floor'],color='#8755a1',ls=':',label='Target-gate oracle')
        ax.set_title(label(r)+' / '+family);ax.set_xlim(-.02,1.02);ax.set_ylim(-.02,1.03)
        if j==0:ax.set_ylabel('Cumulative fraction')
        if i==3:ax.set_xlabel('Attack score')
handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.008))
fig.suptitle('RF11 focus score distributions | fold04 / seed44',fontsize=15);fig.text(.5,.065,'Oracle reuses target benign rows. Curves use the fixed original common-unmatched TCP/UDP cohort.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.09,1,.96));save(fig,'01_focus_ECDF')

rr=sorted([r for r in bounds if r['family']=='mask_mih'],key=lambda r:(r['calibration_device'],r['evaluation_device']));fig,ax=plt.subplots(figsize=(13,10))
for i,r in enumerate(rr):
    color='#27976e' if r['joint_feasible'] else '#c54b4b';lo=r['joint_floor'];hi=r['recall_ceiling'];ax.plot([min(lo,hi),max(lo,hi)],[i,i],color=color,lw=4,alpha=.4)
    ax.scatter(r['source_threshold'],i,color='#347abb',marker='o',s=45,label='Source minimum' if i==0 else None,zorder=3)
    ax.scatter(r['target_gate_floor'],i,color='#df8a24',marker='^',s=50,label='Target FP-gate minimum' if i==0 else None,zorder=3)
    ax.scatter(hi,i,color='#8a3988',marker='|',s=180,label='Recall-preserving maximum' if i==0 else None,zorder=4)
ax.set_yticks(range(20),[label(r) for r in rr]);ax.invert_yaxis();ax.set_xlim(-.02,1.03);ax.set_xlabel('Attack-score threshold');ax.legend(loc='lower right',fontsize=10)
ax.set_title('RF11 mask: necessary per-route threshold bounds\nGreen segment = joint interval exists; red segment = conflicting bounds',pad=15)
fig.text(.5,.01,'Recall maxima use target attack labels for diagnosis only. Feasible count bounds do not imply all global quality gates pass.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.05,1,1));save(fig,'02_threshold_bounds')

POL=['source','target_1pct_oracle','target_gate_oracle','source_and_target_gate_oracle'];pc=['#347abb','#a6a6a6','#de8a29','#2b9578'];fig,axes=plt.subplots(2,2,figsize=(15,10))
for ax,pair in zip(axes.ravel(),FOCUS):
    rows=[next(r for r in summary if (r['calibration_device'],r['evaluation_device'])==pair and r['family']=='mask_mih' and r['policy']==p) for p in POL]
    x=np.arange(3)
    for j,r in enumerate(rows):
        values=[100*r['target_FPR'],100*r['TCP_recall'],100*r['UDP_recall']];bars=ax.bar(x+(j-1.5)*.19,values,width=.18,color=pc[j],label=POL[j]);ax.bar_label(bars,fmt='%.1f',padding=2,fontsize=8)
    ax.set_xticks(x,['Target FPR','Common TCP recall','Common UDP recall']);ax.set_ylim(0,112);ax.set_ylabel('%');ax.set_title(label(rows[0]))
handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,.005));fig.suptitle('RF11 mask: threshold tradeoffs on the same saved scores',fontsize=14)
fig.text(.5,.085,'Oracle policies reuse target rows and are not deployment choices. Common recall uses original 115-feature cohorts.',ha='center',fontsize=10);fig.tight_layout(rect=(0,.12,1,.95));save(fig,'03_focus_tradeoff')
print('Rendered 3 PNG and 3 SVG figures')
