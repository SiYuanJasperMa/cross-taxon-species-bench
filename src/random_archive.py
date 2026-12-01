"""Byte-exact selective extraction from JPEG-heavy DEFLATE TAR archives.

A DEFLATE stored-block run emitting at least 32KiB restores the complete LZ77
dictionary without needing previous archive bytes. We start only at verified
stored-block boundaries, then use zlib and checksum-valid TAR headers. Local
controls compare decoded bytes against normal gzip decoding. No approximate
photo substitution is used.
"""
from .common import *
import argparse,concurrent.futures,io,sqlite3,struct,threading,time,zipfile,zlib
import numpy as np
import requests
from PIL import Image
ARCHIVE_SIZE=198765436676
WINDOW=4*1024*1024
def decode_window(data):
 if data.startswith(b'\x1f\x8b'):
  return zlib.decompressobj(31).decompress(data),0
 positions=[]
 for shift in [0,1]:
  stop=len(data)-((len(data)-shift)%2)
  arr=np.frombuffer(data[shift:stop],dtype='<u2')
  positions.extend((np.flatnonzero((arr[:-1]^arr[1:])==65535)*2+shift).tolist())
 for pos in sorted(positions):
  cursor=pos;total=0
  while cursor+4<len(data):
   length,inverse=struct.unpack_from('<HH',data,cursor)
   if length==0 or length^inverse!=65535 or cursor+4+length>=len(data):break
   total+=length;end=cursor+4+length
   if total>=32768:break
   if data[end]&7!=0:break
   cursor=end+1
  if total<32768:continue
  try:
   decoded=zlib.decompressobj(-15).decompress(b'\x00'+data[pos:])
   if len(decoded)>32768:return decoded,pos
  except zlib.error:continue
 raise ValueError('No independently decodable stored-block run found')
def tar_headers(data):
 out=[];start=0
 while True:
  p=data.find(b'train_val_images/',start)
  if p<0:break
  start=p+1;h=data[p:p+512]
  if len(h)<512 or not h[257:263].startswith(b'ustar'):continue
  try:
   checksum=int(h[148:156].strip(b'\0 '),8);size=int(h[124:136].strip(b'\0 '),8)
   if sum(h[:148])+8*32+sum(h[156:])!=checksum:continue
   name=h[:100].split(b'\0')[0].decode()
   prefix=h[345:500].split(b'\0')[0].decode()
   if prefix:name=prefix+'/'+name
   if not name.endswith('.jpg'):continue
   body=data[p+512:p+512+size] if p+512+size<=len(data) else None
   out.append({'name':name,'size':size,'body':body,'raw_offset':p})
  except (ValueError,UnicodeDecodeError):continue
 return out
def build_index():
 path=ROOT/'data/raw/source-order.sqlite'
 if path.exists():return path
 temp=path.with_suffix('.tmp');db=sqlite3.connect(temp);db.execute('CREATE TABLE images (name TEXT PRIMARY KEY, image_id INTEGER, category_id INTEGER)')
 with zipfile.ZipFile(ROOT/'data/raw/train_val2017.zip') as z:
  for name in ['train2017.json','val2017.json']:
   d=json.loads(z.read(name));categories={a['image_id']:a['category_id'] for a in d['annotations']}
   db.executemany('INSERT INTO images VALUES (?,?,?)',((im['file_name'],im['id'],categories[im['id']]) for im in d['images']));db.commit()
 db.execute('CREATE INDEX image_ids ON images(image_id)');db.commit();db.close();temp.replace(path);return path
class RandomExtractor:
 def __init__(self,workers=8):
  self.plan=read(ROOT/'data/private/source_plan.json');self.url=self.plan['source_archive'];self.targets={r['source_file_name']:r for r in self.plan['cases']};self.cache=ROOT/'data/raw/random_ranges';self.cache.mkdir(exist_ok=True);self.index_path=build_index();self.lock=threading.RLock();self.samples={};self.futures={};self.network=concurrent.futures.ThreadPoolExecutor(max_workers=workers);self.network_bytes=0;self.saved=0
  for p in self.cache.glob('*.meta.json'):
   d=read(p)
   if d.get('headers'):self.samples[d['start']]=d
 def fetch(self,start):
  end=min(start+WINDOW,ARCHIVE_SIZE);path=self.cache/f'{start}-{end}.bin'
  if path.exists() and path.stat().st_size==end-start:return path.read_bytes()
  prefix=ROOT/'data/raw/archive-prefix.gz.part'
  if prefix.exists() and prefix.stat().st_size>=end:
   with open(prefix,'rb') as f:f.seek(start);b=f.read(end-start)
   path.write_bytes(b);return b
  error=None
  def piece(begin,finish):
   error=None
   for attempt in range(3):
    try:
     url=self.url if attempt==0 else self.url+f'?random_source_start={begin}&attempt={attempt}'
     r=requests.get(url,headers={'Range':f'bytes={begin}-{finish-1}'},timeout=(10,60));r.raise_for_status()
     if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {begin}-{finish-1}/{ARCHIVE_SIZE}' or len(r.content)!=finish-begin:raise RuntimeError('Invalid source subrange')
     return r.content
    except Exception as e:error=e
   raise RuntimeError(str(error))
  for attempt in range(3):
   try:
    parts=[(begin,min(begin+512*1024,end)) for begin in range(start,end,512*1024)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
     data=b''.join(pool.map(lambda span:piece(*span),parts))
    if len(data)!=end-start:raise RuntimeError('Incomplete joined source range')
    temp=path.with_suffix('.part');temp.write_bytes(data);temp.replace(path)
    with self.lock:self.network_bytes+=len(data)
    return data
   except Exception as e:error=e
  raise RuntimeError(str(error))
 def sample(self,start):
  start=max(0,min(int(start),ARCHIVE_SIZE-WINDOW))
  with self.lock:
   if start not in self.futures:self.futures[start]=self.network.submit(self.fetch,start)
   future=self.futures[start]
  raw=future.result();decoded,skip=decode_window(raw);headers=tar_headers(decoded);db=sqlite3.connect(self.index_path)
  for h in headers:
   hit=db.execute('SELECT image_id,category_id FROM images WHERE name=?',(h['name'],)).fetchone()
   if hit:h['image_id'],h['category_id']=hit
  db.close();headers=[h for h in headers if 'image_id' in h]
  if not headers:raise RuntimeError('No indexed TAR header in source window')
  ids=[h['image_id'] for h in headers]
  if ids!=sorted(ids):raise RuntimeError('Source image IDs are not monotonic in this window; no binary-search assumption applied')
  info={'start':start,'end':start+len(raw),'dictionary_skip':skip,'first_id':min(ids),'last_id':max(ids),'headers':[{k:v for k,v in h.items() if k!='body'} for h in headers]}
  with self.lock:
   self.samples[start]=info
   dump(self.cache/f'{start}.meta.json',info)
   for h in headers:
    row=self.targets.get(h['name'])
    if row and h['body'] is not None:self.save(row,h['body'],start)
  return info,headers
 def save(self,row,body,offset):
  dest=ROOT/row['image_file']
  with Image.open(io.BytesIO(body)) as im:
   im.verify()
  with Image.open(io.BytesIO(body)) as im:
   if im.size!=(row['width'],row['height']):raise RuntimeError('Decoded source image dimensions do not match validation metadata')
  sha=hashlib.sha256(body).hexdigest()
  if dest.exists():
   if digest(dest)!=sha:raise RuntimeError('Random source bytes differ from an existing official image')
   return
  temp=dest.with_suffix('.random.part');temp.write_bytes(body);temp.replace(dest);self.saved+=1
  dump(ROOT/'data/raw/random_retrieval'/f"{row['case_id']}.json",{'case_id':row['case_id'],'source_file_name':row['source_file_name'],'source_image_id':row['image_id'],'source_url':self.url,'compressed_window_start':offset,'sha256':sha,'exact_original_tar_member':True})
  print('random retained',row['case_id'],'image id',row['image_id'],'total new',self.saved,flush=True)
 def recover(self,row):
  if (ROOT/row['image_file']).exists():return
  target=row['image_id'];lo=0;hi=ARCHIVE_SIZE
  for step in range(28):
   if (ROOT/row['image_file']).exists():return
   with self.lock:
    for node in self.samples.values():
     if node['last_id']<target:lo=max(lo,node['start'])
     if node['first_id']>target:hi=min(hi,node['end'])
   if hi-lo<=4*WINDOW:
    for start in range(max(0,lo-WINDOW),min(ARCHIVE_SIZE-WINDOW,hi)+1,WINDOW//2):
     self.sample(start)
     if (ROOT/row['image_file']).exists():return
    raise RuntimeError('Selected image not recovered within narrowed source interval')
   mid=(lo+hi)//2;node,headers=self.sample(mid)
   if node['last_id']<target:lo=max(lo,mid)
   elif node['first_id']>target:hi=min(hi,mid+WINDOW)
   else:
    # A matching header can cross the end of the decoded window.
    self.sample(max(0,mid-WINDOW//2));self.sample(mid+WINDOW//2)
    if (ROOT/row['image_file']).exists():return
    lo=max(lo,mid-WINDOW);hi=min(hi,mid+2*WINDOW)
  raise RuntimeError('Source search exceeded its bounded step count')
 def close(self):self.network.shutdown(wait=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=6);p.add_argument('--pilot',type=int);a=p.parse_args();extractor=RandomExtractor(max(a.workers,8));needed=[r for r in extractor.plan['cases'] if not (ROOT/r['image_file']).exists()]
 if a.pilot:needed=needed[:a.pilot]
 start=time.time();errors=[]
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
   futures={pool.submit(extractor.recover,row):row for row in needed}
   for f in concurrent.futures.as_completed(futures):
    row=futures[f]
    try:f.result()
    except Exception as e:errors.append({'case_id':row['case_id'],'error':type(e).__name__+': '+str(e)});print('random extraction error',row['case_id'],str(e),flush=True)
 finally:
  extractor.close();dump(ROOT/'results/random_extraction.json',{'requested':len(needed),'new_images':extractor.saved,'available_primary_images':sum((ROOT/r['image_file']).exists() for r in extractor.plan['cases']),'network_bytes':extractor.network_bytes,'elapsed_s':time.time()-start,'errors':errors,'source':'Original iNaturalist 2017 gzip archive, exact TAR member bytes','independent_dictionary_method':'Verified stored-block run supplies the full 32KiB DEFLATE dictionary before any backward references'})
 print('Random extraction finished; new images',extractor.saved,'errors',len(errors),flush=True)
if __name__=='__main__':main()
