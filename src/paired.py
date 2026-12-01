"""Matched-image comparisons with stratified species-cluster bootstrap."""
from .common import *
from collections import defaultdict
import argparse,numpy as np
PAIRS=[('main','species','free','species','mc4'),('main','species','mc2','species','mc4'),('main','species','mc4','species','mc8'),('taxonomy','species','mc4','genus','mc4'),('taxonomy','genus','mc4','family','mc4'),('taxonomy','family','mc4','order','mc4')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--cohort',default='benchmark-v1.0');a=p.parse_args();rows=read(ROOT/'results'/f'{a.cohort}-scored.json')['records'];output={}
 for model in sorted({r['model_key'] for r in rows}):
  output[model]={}
  for block,left_rank,left_kind,right_rank,right_kind in PAIRS:
   left={r['case_id']:r for r in rows if r['model_key']==model and (r['block'],r['rank'],r['kind'])==(block,left_rank,left_kind)};right={r['case_id']:r for r in rows if r['model_key']==model and (r['block'],r['rank'],r['kind'])==(block,right_rank,right_kind)}
   ids=sorted(set(left)&set(right));valid=[cid for cid in ids if left[cid]['status']==right[cid]['status']=='completed'];changes=[int(right[cid]['scores']['correct'])-int(left[cid]['scores']['correct']) for cid in valid];table={'both_correct':0,'left_only':0,'right_only':0,'both_wrong':0};grouped=defaultdict(lambda:defaultdict(list))
   for cid,delta in zip(valid,changes):
    l=left[cid]['scores']['correct'];r=right[cid]['scores']['correct'];table['both_correct' if l and r else 'left_only' if l else 'right_only' if r else 'both_wrong']+=1;grouped[left[cid]['group']][left[cid]['category_id']].append(delta)
   ci=None
   if len(grouped)==len(GROUPS):
    random=np.random.default_rng(SEED);num=np.zeros(2000);den=np.zeros(2000)
    for group in GROUPS:
     clusters=list(grouped[group].values());vals=np.asarray([(sum(c),len(c)) for c in clusters]);indices=random.integers(0,len(vals),size=(2000,len(vals)));num+=vals[indices,0].sum(axis=1);den+=vals[indices,1].sum(axis=1)
    ci=np.quantile(num/den,[.025,.975]).tolist()
   key=f'{block}/{left_rank}-{left_kind}_to_{right_rank}-{right_kind}';output[model][key]={'recorded_pairs':len(ids),'complete_response_pairs':len(valid),'expected_pairs':300 if block=='main' else 100,'right_minus_left_accuracy':sum(changes)/len(changes) if changes else None,'species_cluster_95_ci':ci,'contingency':table,'provider_failure_pairs_excluded_from_scientific_difference':len(ids)-len(valid)}
 dump(ROOT/'results/paired_comparisons.json',{'cohort':a.cohort,'comparisons':output,'interpretation':'Matched completed-response comparisons; attempted/valid coverage retained separately. Cluster resampling preserves all available images of each species within its biological group.'});print('Matched-image comparisons generated')
if __name__=='__main__':main()
