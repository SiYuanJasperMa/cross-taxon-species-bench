"""Read an official archive prefix; retain only selected validation images.
Cache read bytes for resumption. Do not fetch the complete 186GB archive or
silently substitute another year or split.
"""
from .common import *
import argparse,tarfile,time,concurrent.futures,threading
import requests
class CachedPrefix:
 def __init__(self,url,path,max_bytes):
  self.path=path;self.cached=path.stat().st_size if path.exists() else 0;self.offset=0;self.max_bytes=max_bytes;self.last_report=0
  self.old=open(path,'rb',buffering=1024*1024) if self.cached else None;self.add=open(path,'ab',buffering=1024*1024);self.url=url
  self.stop=threading.Event();self.window=12;self.executor=concurrent.futures.ThreadPoolExecutor(max_workers=self.window);self.chunk_size=2*1024*1024;self.futures={};self.index=0;self.chunk=None;self.chunk_path=None
  self.temp_dir=path.parent/'range_chunks';self.temp_dir.mkdir(exist_ok=True)
  for i in range(self.window):self.submit(i)
 def submit(self,i):
  start=self.cached+i*self.chunk_size;end=min(start+self.chunk_size,self.max_bytes)
  if start<end:self.futures[i]=self.executor.submit(self.download,start,end)
 def download(self,start,end):
  dest=self.temp_dir/f'{start}-{end}.part';error=None
  # Reuse validated bytes from earlier larger partial ranges, preserving progress.
  if not dest.exists():
   for old in self.temp_dir.glob('*.part'):
    try:
     lo,hi=map(int,old.stem.split('-'));covered=lo+old.stat().st_size
     if lo<=start and end<=min(hi,covered):
      with open(old,'rb') as source:source.seek(start-lo);data=source.read(end-start)
      if len(data)==end-start:dest.write_bytes(data);return dest
    except (ValueError,FileNotFoundError):continue
  for attempt in range(3):
   if self.stop.is_set():raise RuntimeError('Source download stopped')
   have=dest.stat().st_size if dest.exists() else 0
   if have==end-start:return dest
   begin=start+have
   try:
    # Prefer the normal S3 Range route; validate offsets before consuming bytes.
    # A distinct query is a retry fallback if an intermediary mis-caches a range.
    url=self.url if attempt==0 else self.url+f'?source_range_start={begin}&source_range_end={end-1}'
    with requests.get(url,headers={'Range':f'bytes={begin}-{end-1}'},stream=True,timeout=(10,40)) as response:
     response.raise_for_status()
     if response.status_code!=206 or response.headers.get('Content-Range')!=f'bytes {begin}-{end-1}/198765436676':raise RuntimeError('Unexpected official archive range response')
     with open(dest,'ab',buffering=1024*1024) as output:
      for b in response.iter_content(chunk_size=1024*1024):
       if self.stop.is_set():raise RuntimeError('Source download stopped')
       output.write(b)
    if dest.stat().st_size!=end-start:raise RuntimeError('Partial source range')
    print('range ready MiB',round(start/1024**2),'-',round(end/1024**2),flush=True);return dest
   except Exception as e:
    error=e
    if self.stop.is_set():raise
  raise RuntimeError('Source range failed: '+str(error))
 def read(self,n=-1):
  if n<0:raise ValueError('Unbounded reads are forbidden')
  if self.offset>=self.max_bytes:raise RuntimeError('Configured prefix byte ceiling reached; inspect coverage before extending')
  n=min(n,self.max_bytes-self.offset)
  if self.offset<self.cached:
   b=self.old.read(min(n,self.cached-self.offset));self.offset+=len(b);return b
  if self.chunk is None:
   self.chunk_path=self.futures.pop(self.index).result();self.chunk=open(self.chunk_path,'rb',buffering=1024*1024)
  b=self.chunk.read(n)
  if not b:
   self.chunk.close();self.chunk_path.unlink();self.chunk=None;self.submit(self.index+self.window);self.index+=1
   return self.read(n)
  if b:self.add.write(b);self.offset+=len(b)
  if self.offset-self.last_report>=128*1024*1024:
   self.add.flush();self.last_report=self.offset;print('compressed prefix MiB',round(self.offset/1024**2),flush=True)
  return b
 def close(self):
  if self.old:self.old.close()
  self.add.close()
  self.stop.set()
  if self.chunk:self.chunk.close()
  self.executor.shutdown(wait=False,cancel_futures=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--max-gib',type=float,default=24);p.add_argument('--include-reserves',action='store_true');a=p.parse_args()
 plan=read(ROOT/'data/private/source_plan.json');targets={r['source_file_name']:ROOT/r['image_file'] for r in plan['cases']}
 if a.include_reserves:
  for s in plan['species']:
   for im in s['reserve_images']:targets[im['file_name']]=ROOT/'data/reserve_images'/f"{s['category_id']}-{im['id']}.jpg"
 needed={n:path for n,path in targets.items() if not path.exists()};print('Required entries remaining:',len(needed),flush=True)
 if not needed:return
 stream=CachedPrefix(plan['source_archive'],ROOT/'data/raw/archive-prefix.gz.part',int(a.max_gib*1024**3));start=time.time();seen=0;found=0
 try:
  with tarfile.open(fileobj=stream,mode='r|gz',bufsize=1024*1024) as archive:
   for entry in archive:
    seen+=1
    if entry.name in needed:
     dest=needed.pop(entry.name);dest.parent.mkdir(parents=True,exist_ok=True);body=archive.extractfile(entry).read()
     if len(body)!=entry.size:raise RuntimeError('Truncated image entry')
     temp=dest.with_suffix('.jpg.part');temp.write_bytes(body);temp.replace(dest);found+=1
     print('retained',found,'remaining',len(needed),entry.name,'seconds',round(time.time()-start),flush=True)
    if not needed:break
 finally:
  stream.close();existing=sum((ROOT/r['image_file']).exists() for r in plan['cases'])
  dump(ROOT/'results/extraction.json',{'source':plan['source_archive'],'compressed_prefix_bytes':stream.offset,'entries_seen':seen,'retained_this_attempt':found,'primary_images_downloaded':existing,'primary_images_planned':len(plan['cases']),'missing_entries':list(needed),'elapsed_s':time.time()-start,'source_prefix_not_complete_archive':True})
 if needed:raise RuntimeError(f'{len(needed)} selected entries still missing')
 print('Complete: all requested source-selected validation photos extracted',flush=True)
if __name__=='__main__':main()
