"""Exact scientific-name/synonym normalization and strict choice scoring."""
from .common import *
from collections import defaultdict,Counter
import argparse,csv,re,unicodedata
def normalize(value):
 value=unicodedata.normalize('NFKC',value).replace('\u200b','').strip().strip('`*\"\' ')
 return re.sub(r'\s+',' ',value).casefold().rstrip('.;')
def alias_index(taxonomy):
 names=defaultdict(set);lineages={};genera=set()
 for row in taxonomy['records']:
  if row['status']!='resolved':continue
  species=row['species'];lineages[species]=row;genera.add(normalize(row['genus']))
  for name in row.get('aliases',[])+row.get('common_names',[]):names[normalize(name)].add(species)
 return {n:next(iter(v)) for n,v in names.items() if len(v)==1},lineages,genera,{n:sorted(v) for n,v in names.items() if len(v)>1}
def score_free(text,target,aliases,lineages,genera):
 cleaned=normalize(text);predicted=aliases.get(cleaned);method='exact_alias' if predicted else None
 if not predicted:
  # Accept a single binomial with a short taxonomic author suffix, not a list of guesses.
  m=re.fullmatch(r'([A-Za-z-]+\s+[A-Za-z-]+)(?:\s+\([^\n]{1,100}\))?',text.strip().strip('`*\"\' '))
  if m:predicted=aliases.get(normalize(m.group(1)));method='binomial_with_author' if predicted else None
 lineage=lineages.get(predicted,{})
 genus_only=cleaned if cleaned in genera else None
 result={'correct':predicted==target['species'],'normalized_prediction':predicted or cleaned,'normalization_method':method,'format_valid':bool(predicted),'unresolved_alias':not bool(predicted) and len(cleaned.split())>1,'abstained':cleaned in ['unknown','unsure','uncertain','cannot determine','i do not know'],'genus_only':genus_only}
 result['derived_genus_correct']=bool(lineage.get('genus')==target['genus'] or genus_only==normalize(target['genus']))
 for rank in ['family','order']:result['derived_'+rank+'_correct']=bool(lineage.get(rank)==target[rank])
 return result
def score_choice(text,question):
 m=re.fullmatch(r'\s*([A-Ha-h])\s*[.)]?\s*',text)
 letter=m.group(1).upper() if m else None;valid=letter in {o['letter'] for o in question['options']}
 return {'correct':bool(valid and letter==question['answer']),'normalized_prediction':letter,'format_valid':valid,'normalization_method':'option_letter' if valid else None,'unresolved_alias':False,'abstained':normalize(text) in ['unknown','unsure','uncertain']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--cohort',default='official-labels-v1');p.add_argument('--models',default='gpt61sol,deepseek');a=p.parse_args()
 private=read(ROOT/'data/private/questions.json');tax=read(ROOT/'data/private/taxonomy.json');aliases,lineages,genera,ambiguous=alias_index(tax);by={r['original_category_id']:r for r in tax['records'] if r['status']=='resolved'}
 rows=[];missing=[]
 for key in a.models.split(','):
  for q in private['tasks']:
   path=ROOT/'runs'/a.cohort/key/(q['task_id']+'.json')
   if not path.exists():missing.append({'model_key':key,'task_id':q['task_id']});continue
   r=read(path);s=score_free(r['text'],by[q['category_id']],aliases,lineages,genera) if q['kind']=='free' else score_choice(r['text'],q)
   if r['status']!='completed':s['correct']=False;s['format_valid']=False
   rows.append({'task_id':q['task_id'],'case_id':q['case_id'],'block':q['block'],'rank':q['rank'],'kind':q['kind'],'group':q['group'],'category_id':q['category_id'],'target_species':q['target_species'],'answer':q['answer'],'answer_name':q['answer_name'],'model_key':key,'model':r['model'],'status':r['status'],'text':r['text'],'runtime_s':r['runtime_s'],'usage':r.get('usage'),'attempts':r.get('attempts',[]),'scores':s})
 dump(ROOT/'results'/f'{a.cohort}-scored.json',{'protocol':private['protocol'],'cohort':a.cohort,'questions_sha256':digest(ROOT/'data/private/questions.json'),'records':rows,'missing':missing,'ambiguous_aliases_excluded':ambiguous,'manual_answer_review_completed':False})
 print('Scored',len(rows),'outputs;',len(missing),'not yet run')
if __name__=='__main__':main()
