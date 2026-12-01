"""Retrieve immutable public benchmark definitions, not image copies."""
from .common import *
import argparse,requests
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',default='HuggingFriends/inat2017-cross-taxon-300');p.add_argument('--revision',default='stimuli-v1.0');a=p.parse_args()
 mapping={'source_plan.json':'data/private/source_plan.json','taxonomy.json':'data/private/taxonomy.json','questions.json':'data/private/questions.json','questions.public.json':'data/questions.public.json','benchmark-v1.0.lock.json':'configs/benchmark-v1.0.lock.json','provenance.json':'data/provenance.json'}
 for remote,local in mapping.items():
  r=requests.get(f'https://hf-mirror.com/datasets/{a.repo}/resolve/{a.revision}/benchmark/{remote}',timeout=(10,60));r.raise_for_status();dest=ROOT/local;dest.parent.mkdir(parents=True,exist_ok=True)
  if dest.exists() and dest.read_bytes()!=r.content:raise RuntimeError('Existing definition differs; use a clean checkout rather than replacing a frozen benchmark')
  dest.write_bytes(r.content)
 lock=read(ROOT/'configs/benchmark-v1.0.lock.json')
 for file,expected in lock['files'].items():
  if digest(ROOT/file)!=expected:raise RuntimeError('Definition checksum mismatch: '+file)
 print('Frozen v1.0 metadata and question definitions verified')
if __name__=='__main__':main()
