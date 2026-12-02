"""Matched comparison with fixed BioCLIP using archived four-choice answers."""
from .common import ROOT, read, dump, GROUPS, SEED
from .visual_style import MODEL_ORDER, MODEL_NAMES, SHORT_NAMES, MODEL_COLORS, INK, MUTED
from collections import defaultdict
import numpy as np


def main():
    metrics=read(ROOT/'results/metrics.json')
    rows=[r for r in metrics['records'] if (r['block'],r['rank'],r['kind'])==('main','species','mc4')]
    baseline={r['case_id']:r for r in rows if r['model_key']=='bioclip'}
    assert len(baseline)==300 and all(r['status']=='completed' for r in baseline.values())
    result={'cohort':metrics['cohort'],'primary_condition':'main/species/mc4',
            'baseline':'BioCLIP (fixed pretrained ViT-B/16)', 'n_images':300,
            'baseline_correct':sum(r['scores']['correct'] for r in baseline.values()),
            'baseline_accuracy':metrics['metrics']['bioclip']['main/species/mc4']['accuracy'],
            'interpretation':'VLM-minus-BioCLIP differences on the same photographs, candidates and scoring. Native preprocessing differs; intervals describe this selected sample.',
            'comparisons':{}}
    for model in MODEL_ORDER[:-1]:
        current={r['case_id']:r for r in rows if r['model_key']==model}
        assert set(current)==set(baseline)
        grouped=defaultdict(lambda:defaultdict(list));table={'both_correct':0,'vlm_only':0,'baseline_only':0,'both_wrong':0}
        for cid,r in current.items():
            assert r['status']=='completed'
            v,b=int(r['scores']['correct']),int(baseline[cid]['scores']['correct'])
            grouped[r['group']][r['category_id']].append(v-b)
            table['both_correct' if v and b else 'vlm_only' if v else 'baseline_only' if b else 'both_wrong']+=1
        random=np.random.default_rng(SEED);num=np.zeros(2000);den=np.zeros(2000)
        for group in GROUPS:
            clusters=list(grouped[group].values());vals=np.asarray([(sum(c),len(c)) for c in clusters]);ids=random.integers(0,len(vals),size=(2000,len(vals)))
            num+=vals[ids,0].sum(axis=1);den+=vals[ids,1].sum(axis=1)
        accuracy=metrics['metrics'][model]['main/species/mc4']['accuracy']
        result['comparisons'][model]={'name':MODEL_NAMES[model],'correct':sum(r['scores']['correct'] for r in current.values()),'accuracy':accuracy,
            'vlm_minus_baseline':accuracy-result['baseline_accuracy'],'species_cluster_95_ci':np.quantile(num/den,[.025,.975]).tolist(),'paired_images':300,'contingency':table}
    dump(ROOT/'results/baseline_comparisons.json',result)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8.6,3.5));order=['bioclip']+MODEL_ORDER[:-1];y=np.arange(6)[::-1]
    for yy,model in zip(y,order):
        s=metrics['metrics'][model]['main/species/mc4'];value=s['accuracy'];lo,hi=s['species_cluster_bootstrap_95_ci']
        ax.barh(yy,value,height=.58,color=MODEL_COLORS[model],alpha=.88)
        ax.errorbar(value,yy,xerr=np.asarray([[value-lo],[hi-value]]),color=INK,capsize=2,fmt='none',lw=1.1)
        ax.text(1.015,yy,f'{100*value:.1f}%',va='center',fontsize=10,color=INK)
    ax.axvline(result['baseline_accuracy'],color=MODEL_COLORS['bioclip'],ls=(0,(3,3)),lw=1.2)
    ax.set_yticks(y,['BioCLIP baseline']+[SHORT_NAMES[m] for m in MODEL_ORDER[:-1]])
    ax.set_xlim(0,1.11);ax.set_xticks([0,.25,.5,.75,1],['0','25','50','75','100']);ax.set_xlabel('Four-choice species accuracy (%)')
    ax.set_title('Primary comparison: VLMs against the fixed BioCLIP baseline',fontsize=11,fontweight='bold',pad=12)
    ax.grid(axis='x',color='#e6edf2',lw=.7);ax.set_axisbelow(True)
    for sp in ['top','right','left']:ax.spines[sp].set_visible(False)
    ax.tick_params(axis='y',length=0);fig.tight_layout()
    for ext in ['pdf','png']:fig.savefig(ROOT/'results/figures'/('baseline_comparison.'+ext),dpi=210,bbox_inches='tight')
    plt.close(fig)
    print('BioCLIP baseline comparison generated from 300 paired archived outcomes per VLM')
    for m,v in result['comparisons'].items():print(m,f"delta={100*v['vlm_minus_baseline']:+.1f} pp",'CI',v['species_cluster_95_ci'])


if __name__=='__main__':main()
