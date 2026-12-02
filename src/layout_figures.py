"""Compact column figures for interleaving evidence with paper text."""
from .common import ROOT, read
from .visual_style import MODEL_ORDER, SHORT_NAMES, MODEL_COLORS, INK, MUTED
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from PIL import Image, ImageOps


def main():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.labelcolor':INK,'text.color':INK,'pdf.fonttype':42})
    data=read(ROOT/'results/baseline_comparisons.json')
    fig,ax=plt.subplots(figsize=(4.2,2.7));models=MODEL_ORDER[:-1]
    for i,m in enumerate(models):
        y=4-i;row=data['comparisons'][m];d=row['vlm_minus_baseline']*100;lo,hi=[v*100 for v in row['species_cluster_95_ci']]
        ax.plot([lo,hi],[y,y],color=MODEL_COLORS[m],lw=1.6)
        ax.plot(d,y,'o',color=MODEL_COLORS[m],ms=5)
        ax.text(6.7,y,f'{d:+.1f}',ha='right',va='center',fontsize=8.5)
    ax.axvline(0,color='#778999',ls=(0,(3,3)),lw=1)
    ax.set_xlim(-22,8);ax.set_ylim(-.6,4.6);ax.set_yticks(range(5),[SHORT_NAMES[m] for m in models[::-1]])
    ax.set_xticks([-20,-10,0]);ax.set_xlabel('VLM minus BioCLIP (percentage points)',fontsize=8.5)
    ax.spines['left'].set_visible(False);ax.tick_params(axis='y',length=0)
    ax.grid(axis='x',color='#edf1f4',lw=.6);ax.set_axisbelow(True);fig.tight_layout(pad=.6)
    for ext in ['pdf','png']:fig.savefig(ROOT/'results/figures'/('baseline_gap.'+ext),dpi=240,bbox_inches='tight')
    plt.close(fig)
    metrics=read(ROOT/'results/metrics.json');fig,ax=plt.subplots(figsize=(4.2,2.9))
    ranks=['species','genus','family','order']
    for m in models:
        vals=[100*metrics['metrics'][m]['taxonomy/'+r+'/mc4']['accuracy'] for r in ranks]
        ax.plot(range(4),vals,'-o',lw=1.35,ms=4,color=MODEL_COLORS[m],label=SHORT_NAMES[m])
    ax.set_xticks(range(4),['Species','Genus','Family','Order'],fontsize=8.5)
    ax.set_ylim(65,103);ax.set_yticks([70,80,90,100]);ax.set_ylabel('Accuracy (%)');ax.grid(axis='y',color='#e8eef2',lw=.6)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,-.12),ncol=3,fontsize=7,frameon=False,columnspacing=.8,handlelength=1.5)
    fig.tight_layout(pad=.7)
    for ext in ['pdf','png']:fig.savefig(ROOT/'results/figures'/('rank_vlms_column.'+ext),dpi=240,bbox_inches='tight')
    plt.close(fig)
    fig=plt.figure(figsize=(4.2,3.45),facecolor='white');ax=fig.add_axes([0,0,1,1]);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    ax.text(.04,.97,'One photo, two response formats',fontsize=11,fontweight='bold',color=INK,va='top')
    with Image.open(ROOT/'assets/illustrations/bird.png') as im:
        pic=ImageOps.fit(im.convert('RGB'),(450,450),method=Image.Resampling.LANCZOS)
    pa=fig.add_axes([.045,.56,.34,.33]);pa.imshow(pic);pa.axis('off')
    ax.text(.42,.85,'Free name',fontsize=10,fontweight='bold',color=INK)
    ax.text(.42,.73,'Expected species:\nZonotrichia capensis',fontsize=9,color=INK,linespacing=1.4)
    ax.text(.045,.51,'Illustrative photo',fontsize=7.5,color=MUTED)
    ax.add_patch(FancyBboxPatch((.04,.10),.92,.35,boxstyle='round,pad=.01',facecolor='#f3f7fa',edgecolor='#d9e2e8'))
    ax.text(.07,.395,'Four choices: which species?',fontsize=10,fontweight='bold')
    for i,name in enumerate(['A  Z. leucophrys','B  Z. capensis','C  Z. querula','D  Z. albicollis']):
        x=.07+(i%2)*.45;y=.30-(i//2)*.11
        ax.text(x,y,name,fontsize=9,color='#287748' if i==1 else INK,fontweight='bold' if i==1 else 'normal')
    ax.text(.04,.035,'Z. = Zonotrichia; expected choice B.',fontsize=8,color=MUTED)
    for ext in ['pdf','png']:fig.savefig(ROOT/'results/figures'/('task_example_column.'+ext),dpi=220,bbox_inches='tight')
    plt.close(fig)
    print('Compact baseline-gap and VLM-rank figures generated from unchanged statistics')


if __name__=='__main__':main()
