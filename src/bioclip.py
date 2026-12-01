"""Fixed, non-generative BioCLIP comparison, without fitting new weights.
Free-name comparison searches the full official 2017 species-name pool; it is
closed-vocabulary zero-shot classification, unlike unrestricted VLM generation.
"""
from .common import *
import argparse,io,time
import numpy as np
from PIL import Image,ImageOps
def species_name_pool(source,public):
 return sorted({' '.join(c['name'].split()[:2]) for c in source['categories'] if len(c['name'].split())>=2}|{o['name'] for q in public['tasks'] if q['rank']=='species' for o in q['options']})
def main():
 p=argparse.ArgumentParser();p.add_argument('--cohort',default='official-labels-v1');p.add_argument('--batch-size',type=int,default=16);a=p.parse_args()
 import torch,open_clip
 torch.set_num_threads(4);start=time.time();weights=ROOT/'data/raw/bioclip-model.bin'
 model,_,preprocess=open_clip.create_model_and_transforms('ViT-B-16',pretrained=str(weights),device='cpu');model.eval();tokenizer=open_clip.get_tokenizer('ViT-B-16')
 public=read(ROOT/'data/questions.public.json');source=read(ROOT/'data/raw/val2017.json')
 pool=species_name_pool(source,public)
 all_names=sorted(set(pool)|{o['name'] for q in public['tasks'] for o in q['options']});lookup={n:i for i,n in enumerate(all_names)}
 cache=ROOT/'data/raw/bioclip-text-features.npz';signature={'model_sha256':digest(weights),'names':all_names,'prompt':'a photo of {name}.','open_clip_version':open_clip.__version__}
 if cache.exists() and read(cache.with_suffix('.json'))==signature:
  texts=np.load(cache)['features']
 else:
  values=[]
  with torch.inference_mode():
   for i in range(0,len(all_names),64):
    v=model.encode_text(tokenizer(['a photo of '+n+'.' for n in all_names[i:i+64]]));v=v/v.norm(dim=-1,keepdim=True);values.append(v.cpu().numpy())
  texts=np.concatenate(values);np.savez_compressed(cache,features=texts);dump(cache.with_suffix('.json'),signature)
 image_dir=ROOT/'data/raw/bioclip-image-features';image_dir.mkdir(exist_ok=True);images={q['case_id']:ROOT/q['image_file'] for q in public['tasks'] if (ROOT/q['image_file']).exists()};features={};timing={}
 pending=[]
 for cid,path in images.items():
  dest=image_dir/(cid+'.npz');metadata=image_dir/(cid+'.json')
  if dest.exists() and read(metadata)['source_sha256']==digest(path):features[cid]=np.load(dest)['feature'];timing[cid]=read(metadata)['encoding_s']
  else:pending.append((cid,path))
 with torch.inference_mode():
  for i in range(0,len(pending),a.batch_size):
   part=pending[i:i+a.batch_size];t=time.time();batch=[]
   for cid,path in part:
    with Image.open(path) as image:batch.append(preprocess(ImageOps.exif_transpose(image).convert('RGB')))
   v=model.encode_image(torch.stack(batch));v=v/v.norm(dim=-1,keepdim=True);values=v.cpu().numpy();elapsed=(time.time()-t)/len(part)
   for (cid,path),value in zip(part,values):
    features[cid]=value;timing[cid]=elapsed;np.savez_compressed(image_dir/(cid+'.npz'),feature=value);dump(image_dir/(cid+'.json'),{'source_sha256':digest(path),'encoding_s':elapsed,'model_sha256':signature['model_sha256']})
   print('BioCLIP image embeddings',min(i+a.batch_size,len(pending)),'/',len(pending),flush=True)
 count=0
 for q in public['tasks']:
  if q['case_id'] not in features:continue
  dest=ROOT/'runs'/a.cohort/'bioclip'/(q['task_id']+'.json')
  if dest.exists():continue
  names=pool if q['kind']=='free' else [o['name'] for o in q['options']];ids=[lookup[n] for n in names];scores=texts[ids]@features[q['case_id']];top=np.argsort(-scores)[:5];prediction=names[int(top[0])];answer=prediction if q['kind']=='free' else q['options'][int(top[0])]['letter']
  dump(dest,{'protocol':public['protocol'],'task_id':q['task_id'],'case_id':q['case_id'],'block':q['block'],'kind':q['kind'],'rank':q['rank'],'model_key':'bioclip','model':'BioCLIP ViT-B/16 (fixed pretrained encoder)','status':'completed','text':answer,'runtime_s':timing[q['case_id']],'attempts':[],'usage':None,'api_cost':None,'response':None,'top_candidates':[{'name':names[int(j)],'cosine':float(scores[j])} for j in top],'free_label_pool_size':len(pool) if q['kind']=='free' else None,'model_revision':'ce901ab3c6a913f9e9ef94ce6d27761069f4f01c','model_sha256':signature['model_sha256'],'preprocessing':'Official CLIP RGB center-crop/resize 224px','no_new_training':True})
  count+=1
 dump(ROOT/'results/bioclip_audit.json',{'model_revision':'ce901ab3c6a913f9e9ef94ce6d27761069f4f01c','model_sha256':signature['model_sha256'],'new_records':count,'available_images':len(images),'elapsed_s':time.time()-start,'architecture':'ViT-B/16','non_generative':True,'no_new_training':True,'free_label_pool_size':len(pool),'free_task_note':'Closed-vocabulary full-2017-pool retrieval baseline, distinct from unrestricted species-name generation.','pretrained_data':'TreeOfLife-10M, including iNat21, BIOSCAN-1M and EOL; overlap with these public observations is not ruled out.'})
 print('BioCLIP saved',count,'new question predictions')
if __name__=='__main__':main()
