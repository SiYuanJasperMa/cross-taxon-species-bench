"""Stateless image-only model calls; no tools, labels, filenames or other answers."""
from .common import *
import argparse,base64,concurrent.futures,io,time,threading
from PIL import Image,ImageOps
import httpx
def image_data(path,max_dimension):
 with Image.open(path) as source:
  im=ImageOps.exif_transpose(source).convert('RGB');im.thumbnail((max_dimension,max_dimension));buf=io.BytesIO();im.save(buf,format='JPEG',quality=95)
 data=buf.getvalue();return 'data:image/jpeg;base64,'+base64.b64encode(data).decode(),hashlib.sha256(data).hexdigest()
def text_output(data):
 return ''.join(c.get('text','') for o in data.get('output',[]) for c in o.get('content',[]) if c.get('type')=='output_text')
def execute(q,model_key,config,cohort):
 dest=ROOT/'runs'/cohort/model_key/(q['task_id']+'.json')
 if dest.exists():return read(dest)
 image=ROOT/q['image_file']
 if not image.exists():return {'task_id':q['task_id'],'status':'not_started_missing_image'}
 encoded,image_sha=image_data(image,config['image_max_dimension'])
 payload={'model':config['models'][model_key],'input':[{'role':'user','content':[{'type':'input_text','text':q['prompt']},{'type':'input_image','image_url':encoded}]}],'max_output_tokens':config['max_output_tokens'],'reasoning':{'effort':config['reasoning']}}
 key=(ROOT/config['api_key_file']).resolve().read_text().strip();attempts=[];start=time.time();response=None
 for attempt in range(config['network_attempts']):
  try:
   with httpx.Client(timeout=config['timeout_s'],trust_env=False) as client:
    raw=client.post(config['base_url']+'/responses',headers={'Authorization':'Bearer '+key},json=payload)
   data=raw.json();attempts.append({'http_status':raw.status_code,'status':data.get('status'),'elapsed_s':time.time()-start})
   if raw.status_code in [429,502,503,504] and attempt+1<config['network_attempts']:
    time.sleep(2*(attempt+1));continue
   response=data;break
  except (httpx.TimeoutException,httpx.NetworkError) as e:
   attempts.append({'error':type(e).__name__+': '+str(e),'elapsed_s':time.time()-start})
   if attempt+1<config['network_attempts']:time.sleep(2*(attempt+1))
  except Exception as e:
   attempts.append({'error':type(e).__name__+': '+str(e),'elapsed_s':time.time()-start});break
 text=text_output(response or {})
 status='completed' if response and response.get('status')=='completed' and text else 'api_failure'
 if response and response.get('status')=='incomplete':status='incomplete'
 record={'protocol':config['protocol'],'task_id':q['task_id'],'case_id':q['case_id'],'block':q['block'],'kind':q['kind'],'rank':q['rank'],'model_key':model_key,'model':config['models'][model_key],'status':status,'text':text,'runtime_s':time.time()-start,'attempts':attempts,'usage':(response or {}).get('usage'),'response':response,'input_image_sha256':image_sha,'input_prompt_sha256':hashlib.sha256(q['prompt'].encode()).hexdigest(),'private_labels_in_payload':False,'api_cost':None}
 dump(dest,record);print(model_key,q['task_id'],status,repr(text[:120]),'seconds',round(record['runtime_s'],1),flush=True);return record
def main():
 p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/models.json');p.add_argument('--models',default='gpt61sol,deepseek');p.add_argument('--cohort',default='official-labels-v1');p.add_argument('--smoke',action='store_true');p.add_argument('--limit',type=int);p.add_argument('--workers',type=int);a=p.parse_args()
 config=read(a.config);public=read(ROOT/'data/questions.public.json');tasks=public['tasks'];keys=a.models.split(',')
 if a.smoke:
  plan=read(ROOT/'data/private/source_plan.json');ids=[]
  for group in GROUPS:
   available=[r['case_id'] for r in plan['cases'] if r['group']==group and (ROOT/r['image_file']).exists()]
   if available:ids.append(available[0])
  tasks=[q for q in tasks if q['case_id'] in ids and q['block']=='main']
 if a.limit:tasks=tasks[:a.limit]
 cohort=ROOT/'runs'/a.cohort;cohort.mkdir(parents=True,exist_ok=True)
 frozen={'config':config,'public_questions_sha256':digest(ROOT/'data/questions.public.json'),'source_hashes':{n:digest(ROOT/'src'/n) for n in ['run.py','common.py']}}
 freeze=cohort/'protocol.json'
 if freeze.exists() and read(freeze)!=frozen:raise RuntimeError('Cohort protocol changed; use a new cohort without overwriting earlier results')
 if not freeze.exists():dump(freeze,frozen)
 work=[(q,k) for q in tasks for k in keys]
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers or config['workers']) as ex:
  futures=[ex.submit(execute,q,k,config,a.cohort) for q,k in work]
  for f in concurrent.futures.as_completed(futures):f.result()
 records=[]
 for q,k in work:
  path=cohort/k/(q['task_id']+'.json')
  if path.exists():records.append(read(path))
 dump(ROOT/'results'/f'{a.cohort}-coverage.json',{'requested':len(work),'records':len(records),'complete_responses':sum(r['status']=='completed' for r in records),'models':keys,'image_only_independent_requests':True})
 print('Matrix finished:',len(records),'saved /',len(work),'requested')
if __name__=='__main__':main()
