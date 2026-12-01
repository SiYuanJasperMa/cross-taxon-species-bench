"""Fixed five-model extension of the existing stateless image-only runner.
Completed earlier answers are imported byte-for-byte after stimulus checks.
"""
from .common import *
from .run import execute,image_data
import argparse,concurrent.futures,shutil
MODELS={'gpt61sol':'traex/GPT-6.1-Sol','deepseek':'traex/DeepSeek-V4.1-Flash','gpt56sol':'traex/GPT-5.6-Sol','glm54':'traex/GLM-5.4','seed21':'traex/Seed-2.1-Pro-0915'}
def freeze(config,cohort):
 contract={'benchmark':'iNaturalist-2017-cross-taxon-300-v1.0','planned_images':300,'species':60,'clades':10,'tasks_per_model':1600,'extra_human_screening_required':False,'scientific_failure_rerolls':False,'config':config,'files':{n:digest(ROOT/n) for n in ['data/private/source_plan.json','data/private/taxonomy.json','data/private/questions.json','data/questions.public.json']},'generation_sources':{n:digest(ROOT/'src'/n) for n in ['run.py','run_matrix.py','common.py']},'scoring_source':digest(ROOT/'src/score.py'),'transport_amendment':'Common HTTP timeout is 300s after the GPT-5.6 image preflight completed at 277.6s. Previously completed 120s responses are reused; no previously incorrect answer is rerolled.'}
 path=ROOT/'runs'/cohort/'protocol.json'
 if path.exists() and read(path)!=contract:raise RuntimeError('Frozen v1.0 protocol differs; inspect rather than overwriting')
 if not path.exists():dump(path,contract)
 lock=ROOT/'configs/benchmark-v1.0.lock.json'
 if not lock.exists():dump(lock,contract)
 return contract
def import_existing(config,cohort):
 origin=ROOT/'runs/official-labels-v1';questions={q['task_id']:q for q in read(ROOT/'data/questions.public.json')['tasks']};hashes={};imports=[]
 old=read(origin/'protocol.json')
 if old['public_questions_sha256']!=digest(ROOT/'data/questions.public.json'):raise RuntimeError('Earlier stimuli differ')
 for k in ['reasoning','max_output_tokens','image_max_dimension','image_encoding','network_attempts']:
  if old['config'][k]!=config[k]:raise RuntimeError('Scientific request settings differ: '+k)
 for model in ['gpt61sol','deepseek','bioclip']:
  for path in sorted((origin/model).glob('*.json')):
   dest=ROOT/'runs'/cohort/model/path.name
   if dest.exists():continue
   row=read(path);q=questions[row['task_id']]
   if model!='bioclip':
    if row['model']!=config['models'][model]:raise RuntimeError('Model route differs')
    if row['input_prompt_sha256']!=hashlib.sha256(q['prompt'].encode()).hexdigest():raise RuntimeError('Prompt changed')
    cid=q['case_id']
    if cid not in hashes:hashes[cid]=image_data(ROOT/q['image_file'],config['image_max_dimension'])[1]
    if row['input_image_sha256']!=hashes[cid]:raise RuntimeError('Earlier image bytes changed')
   dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest);imports.append({'from':str(path.relative_to(ROOT)),'to':str(dest.relative_to(ROOT)),'sha256':digest(path),'scientific_correctness_not_used_for_selection':True})
 if imports:
  previous=ROOT/'runs'/cohort/'imports.json';existing=read(previous) if previous.exists() else [];dump(previous,existing+imports)
 print('Imported unchanged earlier outputs:',len(imports),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/models-v1.0.json');p.add_argument('--cohort',default='vision-v1.0');p.add_argument('--models',default=','.join(MODELS));p.add_argument('--smoke',action='store_true');p.add_argument('--workers-per-model',type=int,default=2);a=p.parse_args()
 config=read(a.config);freeze(config,a.cohort);import_existing(config,a.cohort);tasks=read(ROOT/'data/questions.public.json')['tasks']
 if a.smoke:
  plan=read(ROOT/'data/private/source_plan.json');ids=[]
  for group in GROUPS:
   available=[r['case_id'] for r in plan['cases'] if r['group']==group and (ROOT/r['image_file']).exists()]
   if available:ids.append(available[0])
  tasks=[q for q in tasks if q['case_id'] in ids and q['block']=='main']
 pools=[];futures=[]
 for key in a.models.split(','):
  pool=concurrent.futures.ThreadPoolExecutor(max_workers=a.workers_per_model);pools.append(pool)
  futures.extend(pool.submit(execute,q,key,config,a.cohort) for q in tasks)
 try:
  for f in concurrent.futures.as_completed(futures):f.result()
 finally:
  for pool in pools:pool.shutdown(wait=True)
 counts={}
 for key in a.models.split(','):
  rows=[read(p) for p in (ROOT/'runs'/a.cohort/key).glob('*.json')];counts[key]={'saved':len(rows),'completed':sum(r['status']=='completed' for r in rows),'planned':1600}
 dump(ROOT/'results/multi-model-coverage.json',counts);print('Model matrix pass completed:',counts,flush=True)
if __name__=='__main__':main()
