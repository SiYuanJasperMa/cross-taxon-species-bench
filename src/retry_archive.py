"""Retry exact missing members with overlapping decode windows.
Use after the first extractor stops; never replace selected image identities.
"""
from .common import *
from .random_archive import RandomExtractor,WINDOW,ARCHIVE_SIZE,decode_window,tar_headers
import argparse,concurrent.futures,sqlite3,time
class OverlappingExtractor(RandomExtractor):
 def sample(self,start):
  try:return super().sample(start)
  except (ValueError,RuntimeError) as error:
   if not any(s in str(error) for s in ['No indexed TAR header','No independently decodable']):raise
  start=max(0,min(int(start),ARCHIVE_SIZE-WINDOW));before=max(0,start-WINDOW)
  raw=self.fetch(before)
  if start!=before:raw+=self.fetch(before+WINDOW)
  if before+len(raw)+WINDOW<=ARCHIVE_SIZE:raw+=self.fetch(before+len(raw))
  decoded,skip=decode_window(raw);headers=tar_headers(decoded);db=sqlite3.connect(self.index_path)
  for h in headers:
   hit=db.execute('SELECT image_id,category_id FROM images WHERE name=?',(h['name'],)).fetchone()
   if hit:h['image_id'],h['category_id']=hit
  db.close();headers=[h for h in headers if 'image_id' in h]
  if not headers:raise RuntimeError('No indexed header even in overlapping source windows')
  ids=[h['image_id'] for h in headers]
  if ids!=sorted(ids):raise RuntimeError('Source ordering contract failed')
  info={'start':before,'end':before+len(raw),'dictionary_skip':skip,'first_id':min(ids),'last_id':max(ids),'overlapping_fallback':True,'headers':[{k:v for k,v in h.items() if k!='body'} for h in headers]}
  with self.lock:
   self.samples[before]=info;dump(self.cache/f'{before}.meta.json',info)
   for h in headers:
    row=self.targets.get(h['name'])
    if row and h['body'] is not None:self.save(row,h['body'],before)
  return info,headers
 def recover(self,row):
  if (ROOT/row['image_file']).exists():return
  target=row['image_id'];lo=0;hi=ARCHIVE_SIZE
  for step in range(36):
   if (ROOT/row['image_file']).exists():return
   with self.lock:
    for node in self.samples.values():
     if node['last_id']<target:lo=max(lo,node['start'])
     if node['first_id']>target:hi=min(hi,node['end'])
   if hi-lo<=6*WINDOW:
    for pos in range(max(0,lo-WINDOW),min(ARCHIVE_SIZE-WINDOW,hi)+1,WINDOW//2):
     self.sample(pos)
     if (ROOT/row['image_file']).exists():return
    raise RuntimeError('Exact member not found in narrowed source interval')
   node,headers=self.sample((lo+hi)//2)
   if node['last_id']<target:lo=max(lo,node['start'])
   elif node['first_id']>target:hi=min(hi,node['end'])
   else:
    for pos in [max(0,node['start']-WINDOW//2),min(ARCHIVE_SIZE-WINDOW,node['end']-WINDOW//2)]:self.sample(pos)
    if (ROOT/row['image_file']).exists():return
    lo=max(lo,node['start']-WINDOW);hi=min(hi,node['end']+WINDOW)
  raise RuntimeError('Bounded source retry exhausted')
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=6);a=p.parse_args();e=OverlappingExtractor(max(8,a.workers));rows=[r for r in e.plan['cases'] if not (ROOT/r['image_file']).exists()];errors=[];start=time.time()
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
   futures={pool.submit(e.recover,r):r for r in rows}
   for future in concurrent.futures.as_completed(futures):
    r=futures[future]
    try:future.result()
    except Exception as x:errors.append({'case_id':r['case_id'],'error':type(x).__name__+': '+str(x)});print('exact retry error',r['case_id'],str(x),flush=True)
 finally:
  e.close();dump(ROOT/'results/random_retry.json',{'requested':len(rows),'new_images':e.saved,'available_images':sum((ROOT/r['image_file']).exists() for r in e.plan['cases']),'errors':errors,'elapsed_s':time.time()-start,'network_bytes':e.network_bytes,'original_ids_changed':False})
 print('Exact source retry finished',flush=True)
if __name__=='__main__':main()
