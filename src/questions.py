"""Freeze nested candidates and balanced positions without model-dependent choices."""
from .common import *
from collections import Counter,defaultdict
RANKS=['species','genus','family','order']
def distance(target,other,rank):
 parents={'species':['genus','family','order','group','phylum','kingdom'],'genus':['family','order','group','phylum','kingdom'],'family':['order','group','phylum','kingdom'],'order':['group','phylum','kingdom']}[rank]
 for i,parent in enumerate(parents):
  if target.get(parent) and target.get(parent)==other.get(parent):return i
 return len(parents)
def candidates(target,pool,rank,key,n):
 best={}
 for other in pool:
  name=other[rank]
  if name.casefold()==target[rank].casefold():continue
  d=distance(target,other,rank)
  if name not in best or d<best[name][0]:best[name]=(d,other)
 groups=defaultdict(list)
 for name,(d,other) in best.items():groups[d].append((name,d,other['group']))
 rows=[]
 for d in sorted(groups):
  items=sorted(groups[d]);rng(key+':distance:'+str(d)).shuffle(items);rows.extend(items)
 if len(rows)<n:raise RuntimeError('Not enough distinct '+rank+' candidates for '+target['species'])
 return rows[:n]
def balanced_positions(rows,k,key):
 output={}
 for group in GROUPS:
  subset=[(i,r) for i,r in enumerate(rows) if r['group']==group]
  positions=[i%k for i,r in subset];rng(key+':positions:'+group).shuffle(positions)
  output.update({r['case_id']:v for (_,r),v in zip(subset,positions)})
 return output
def item(row,target,rank,kind,position,distractors,block):
 options=[v[0] for v in distractors];rng('order:'+block+':'+row['case_id']+':'+kind+':'+rank).shuffle(options);options.insert(position,target[rank])
 names=[{'letter':chr(65+i),'name':name} for i,name in enumerate(options)]
 question=('Which '+rank+' identifies the main organism in this photograph? Choose one answer from the scientific names below. Return only the option letter.\n\n'+'\n'.join(o['letter']+'. '+o['name'] for o in names))
 return {'task_id':f"{block}-{row['case_id']}-{rank}-{kind}",'block':block,'case_id':row['case_id'],'rank':rank,'kind':kind,'image_file':row['image_file'],'prompt':question,'options':names,'answer':chr(65+position),'answer_name':target[rank],'group':row['group'],'target_species':target['species'],'category_id':row['category_id'],'distractor_distances':[{'name':x[0],'distance_level':x[1],'source_group':x[2]} for x in distractors]}
def main():
 path=ROOT/'data/private/questions.json'
 if path.exists():print('Reuse frozen question matrix');return
 plan=read(ROOT/'data/private/source_plan.json');tax=read(ROOT/'data/private/taxonomy.json')
 if tax['target_mapping_failures']:raise RuntimeError('Unresolved target taxonomy')
 pool=[r for r in tax['records'] if r['status']=='resolved'];by={r['original_category_id']:r for r in pool};rows=plan['cases'];questions=[]
 for row in rows:
  t=by[row['category_id']]
  questions.append({'task_id':f"main-{row['case_id']}-species-free",'block':'main','case_id':row['case_id'],'rank':'species','kind':'free','image_file':row['image_file'],'prompt':'Identify the main organism in this photograph to species. Return only its scientific binomial name (genus and species), without an explanation.','options':[],'answer':t['species'],'answer_name':t['species'],'group':row['group'],'target_species':t['species'],'category_id':row['category_id']})
 position={k:balanced_positions(rows,k,'main:'+str(k)) for k in [2,4,8]}
 for row in rows:
  t=by[row['category_id']];d=candidates(t,pool,'species','main:'+row['case_id'],7)
  for k in [2,4,8]:questions.append(item(row,t,'species','mc'+str(k),position[k][row['case_id']],d[:k-1],'main'))
 # Ten images per clade: all six target species represented at least once.
 selected=[]
 for group in GROUPS:
  by_species=defaultdict(list)
  for row in rows:
   if row['group']==group:by_species[row['category_id']].append(row)
  species=sorted(by_species);rng('granularity-species:'+group).shuffle(species)
  for j,sid in enumerate(species):
   ims=by_species[sid][:];rng('granularity-images:'+str(sid)).shuffle(ims);selected.extend(ims[:2 if j<4 else 1])
 for rank in RANKS:
  pos=balanced_positions(selected,4,'taxonomy:'+rank)
  for row in selected:
   t=by[row['category_id']];d=candidates(t,pool,rank,'taxonomy:'+row['case_id']+':'+rank,3)
   questions.append(item(row,t,rank,'mc4',pos[row['case_id']],d,'taxonomy'))
 # Audit content nesting, candidate uniqueness, and correct-position balance.
 for row in rows:
  qs=[q for q in questions if q['case_id']==row['case_id'] and q['block']=='main' and q['kind']!='free']
  sets=[{o['name'] for o in q['options']} for q in qs]
  if not (sets[0]<sets[1]<sets[2]):raise RuntimeError('Candidate sets are not nested')
 for q in questions:
  if q['options'] and len({o['name'] for o in q['options']})!=len(q['options']):raise RuntimeError('Duplicate candidate')
 counts={}
 for block,rank,kind in sorted({(q['block'],q['rank'],q['kind']) for q in questions}):
  part=[q for q in questions if (q['block'],q['rank'],q['kind'])==(block,rank,kind)];c=Counter(q['answer'] for q in part)
  if kind!='free' and max(c.values())-min(c.values())>1:raise RuntimeError('Unbalanced answer positions')
  counts[block+'/'+rank+'/'+kind]={'tasks':len(part),'answer_positions':dict(c) if kind!='free' else None}
 dump(path,{'protocol':plan['protocol'],'source_plan_sha256':digest(ROOT/'data/private/source_plan.json'),'taxonomy_sha256':digest(ROOT/'data/private/taxonomy.json'),'tasks':questions,'granularity_cases':[r['case_id'] for r in selected],'expected_tasks_per_model':1600})
 public=[{k:v for k,v in q.items() if k in ['task_id','block','case_id','rank','kind','image_file','prompt','options']} for q in questions]
 dump(ROOT/'data/questions.public.json',{'protocol':plan['protocol'],'tasks':public})
 dump(ROOT/'results/question_audit.json',{'counts':counts,'total':len(questions),'main_nested_candidates':True,'positions_balanced':True,'granularity_clades':dict(Counter(r['group'] for r in selected)),'rank_distractor_note':'When a clade has fewer than four distinct orders, candidates expand to the same phylum or kingdom; choice count remains four. Distances are retained per task.'})
 print('Frozen',len(questions),'independent questions per model')
if __name__=='__main__':main()
