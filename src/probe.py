from pathlib import Path
import base64,json,io,time,concurrent.futures,argparse
from PIL import Image,ImageDraw
import httpx
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/models.json');args=p.parse_args()
old=json.loads(args.config.read_text())
key=(ROOT/old['api_key_file']).resolve().read_text().strip()
im=Image.new('RGB',(360,240),'white');d=ImageDraw.Draw(im)
for x in [30,135,240]:d.ellipse((x,70,x+65,135),fill='red')
im.save(ROOT/'data/raw/vision_probe.png');buf=io.BytesIO();im.save(buf,format='PNG')
url='data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
def call(model):
 t=time.time()
 payload={'model':model,'input':[{'role':'user','content':[{'type':'input_text','text':'How many red circles are visible? Answer with a single integer only.'},{'type':'input_image','image_url':url}]}],'max_output_tokens':2048,'reasoning':{'effort':'low'}}
 try:
  with httpx.Client(timeout=120,trust_env=False) as client:
   resp=client.post(old['base_url']+'/responses',headers={'Authorization':'Bearer '+key},json=payload)
   data=resp.json();text=''.join(c.get('text','') for o in data.get('output',[]) for c in o.get('content',[]) if c.get('type')=='output_text')
   out={'model':model,'http_status':resp.status_code,'status':data.get('status'),'text':text,'elapsed_s':time.time()-t,'usage':data.get('usage'),'passed':resp.status_code==200 and data.get('status')=='completed' and text.strip()=='3'}
   (ROOT/'results'/('probe-'+model.split('/')[-1]+'.json')).write_text(json.dumps({'result':out,'response':data},indent=2));return out
 except Exception as e:return {'model':model,'error':type(e).__name__+': '+str(e),'elapsed_s':time.time()-t,'passed':False}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(call,[old['models']['gpt61sol'],old['models']['deepseek']]))
(ROOT/'results/api_probe.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2),flush=True)
