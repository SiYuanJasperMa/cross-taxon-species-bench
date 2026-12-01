"""Queue-aware Responses transport for the same frozen single-image tasks.
Streaming changes the local wire protocol, not the native generation request.
Only completed old answers are reused; transport failures remain in an audit.
"""
from .common import *
from .run import image_data,text_output
import argparse,concurrent.futures,shutil,time
import httpx
def sse_messages(lines):
 data=[]
 for line in lines:
  if not line:
   if data:
    value='\n'.join(data);data=[]
    if value!='[DONE]':yield json.loads(value)
  elif line.startswith('data:'):data.append(line[5:].lstrip())
 if data and '\n'.join(data)!='[DONE]':yield json.loads('\n'.join(data))
def execute_stream(q,key,config,cohort):
 dest=ROOT/'runs'/cohort/key/(q['task_id']+'.json')
 if dest.exists():return read(dest)
 source=ROOT/q['image_file']
 if not source.exists():return None
 url,sha=image_data(source,config['image_max_dimension']);payload={'model':config['models'][key],'input':[{'role':'user','content':[{'type':'input_text','text':q['prompt']},{'type':'input_image','image_url':url}]}],'reasoning':{'effort':config['reasoning']},'max_output_tokens':config['max_output_tokens'],'stream':True}
 secret=(ROOT/config['api_key_file']).resolve().read_text().strip();start=time.time();attempts=[];response=None
 for attempt in range(config['network_attempts']):
  try:
   with httpx.Client(timeout=config['timeout_s'],trust_env=False) as client:
    with client.stream('POST',config['base_url']+'/responses',headers={'Authorization':'Bearer '+secret},json=payload) as r:
     r.raise_for_status()
     for event in sse_messages(r.iter_lines()):
      if event.get('type') in ['response.completed','response.failed','response.incomplete']:
       response=event['response'];break
   attempts.append({'attempt':attempt+1,'status':(response or {}).get('status'),'runtime_s':time.time()-start})
   if response is not None:break
   raise RuntimeError('Stream ended without a terminal response')
  except Exception as e:
   attempts.append({'attempt':attempt+1,'error':type(e).__name__+': '+str(e),'runtime_s':time.time()-start})
   if attempt+1<config['network_attempts']:time.sleep(2*(attempt+1))
 text=text_output(response or {});status='completed' if response and response.get('status')=='completed' and text else 'api_failure'
 if response and response.get('status')=='incomplete':status='incomplete'
 record={'protocol':config['protocol'],'task_id':q['task_id'],'case_id':q['case_id'],'block':q['block'],'kind':q['kind'],'rank':q['rank'],'model_key':key,'model':config['models'][key],'status':status,'text':text,'runtime_s':time.time()-start,'attempts':attempts,'usage':(response or {}).get('usage'),'response':response,'input_image_sha256':sha,'input_prompt_sha256':hashlib.sha256(q['prompt'].encode()).hexdigest(),'private_labels_in_payload':False,'api_cost':None,'transport':'queue-aware Responses SSE','timeout_semantics':'300s socket inactivity; native activity/queue heartbeats do not trigger a duplicate request'}
 dump(dest,record);print(key,q['task_id'],status,repr(text[:120]),'seconds',round(record['runtime_s'],1),flush=True);return record
def import_previous(config,cohort):
 questions={q['task_id']:q for q in read(ROOT/'data/questions.public.json')['tasks']};cache={};imports=[];failures=[]
 for old_cohort in ['official-labels-v1','vision-v1.0','vision-v1.0-stream']:
  if old_cohort==cohort:continue
  for key in list(config['models'])+['bioclip']:
   for file in sorted((ROOT/'runs'/old_cohort/key).glob('*.json')):
    row=read(file);q=questions[row['task_id']];dest=ROOT/'runs'/cohort/key/file.name
    if row['status']!='completed':failures.append({'source':str(file.relative_to(ROOT)),'status':row['status'],'sha256':digest(file)});continue
    if dest.exists():continue
    if key!='bioclip':
     if row['model']!=config['models'][key] or row['input_prompt_sha256']!=hashlib.sha256(q['prompt'].encode()).hexdigest():raise RuntimeError('Earlier stimulus/model mismatch')
     if q['case_id'] not in cache:cache[q['case_id']]=image_data(ROOT/q['image_file'],config['image_max_dimension'])[1]
     if row['input_image_sha256']!=cache[q['case_id']]:raise RuntimeError('Earlier image changed')
    dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,dest);imports.append({'from':str(file.relative_to(ROOT)),'to':str(dest.relative_to(ROOT)),'sha256':digest(file),'correctness_not_used_for_selection':True})
 path=ROOT/'runs'/cohort/'imports.json';previous=read(path) if path.exists() else [];known={r['to'] for r in previous};dump(path,previous+[r for r in imports if r['to'] not in known])
 dump(ROOT/'runs'/cohort/'prior_transport_failures.json',failures);print('Imported prior delivered answers',len(imports),'transport failures retained',len(failures),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/models-v1.0.json');p.add_argument('--cohort',default='vision-v1.0-stream');p.add_argument('--models',default='gpt61sol,deepseek,gpt56sol,glm54,seed21');p.add_argument('--smoke',action='store_true');p.add_argument('--workers-per-model',type=int,default=2);a=p.parse_args();config=read(a.config)
 lock=read(ROOT/'configs/benchmark-v1.0.lock.json')
 for file,expected in lock['files'].items():
  if digest(ROOT/file)!=expected:raise RuntimeError('Frozen benchmark definition changed: '+file)
 if digest(ROOT/'src/score.py')!=lock['scoring_source']:raise RuntimeError('Frozen scoring rule changed')
 contract={'benchmark_version':'v1.0','benchmark_definition_files':lock['files'],'scoring_source':lock['scoring_source'],'request_settings':config,'transport':'SSE; same native request as non-streaming; 300s inactivity timeout','sources':{n:digest(ROOT/'src'/n) for n in ['run_stream.py','run.py','common.py']}}
 path=ROOT/'runs'/a.cohort/'protocol.json'
 if path.exists() and read(path)!=contract:raise RuntimeError('Streaming cohort changed')
 if not path.exists():dump(path,contract)
 import_previous(config,a.cohort);tasks=read(ROOT/'data/questions.public.json')['tasks']
 if a.smoke:
  plan=read(ROOT/'data/private/source_plan.json');ids=[]
  for group in GROUPS:
   choices=[r['case_id'] for r in plan['cases'] if r['group']==group and (ROOT/r['image_file']).exists()]
   if choices:ids.append(choices[0])
  tasks=[q for q in tasks if q['case_id'] in ids and q['block']=='main']
 pools=[];futures=[]
 try:
  for key in a.models.split(','):
   pool=concurrent.futures.ThreadPoolExecutor(max_workers=a.workers_per_model);pools.append(pool);futures.extend(pool.submit(execute_stream,q,key,config,a.cohort) for q in tasks)
  for f in concurrent.futures.as_completed(futures):f.result()
 finally:
  for pool in pools:pool.shutdown(wait=True)
 print('Streaming pass completed',flush=True)
if __name__=='__main__':main()
