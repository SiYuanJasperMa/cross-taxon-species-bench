"""Publish reviewed course artifacts; source photographs remain local."""
from pathlib import Path
import argparse,json,os,re,shutil,zipfile
ROOT=Path(__file__).resolve().parents[1]
def package(key,token):
 files=[]
 for n in ['README.md','DECISIONS.md','requirements.txt','requirements.lock.txt','requirements-bioclip.txt','requirements-presentation.txt']:
  if (ROOT/n).exists():files.append(ROOT/n)
 for folder in ['src','tests','scripts']:
  files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.py','.sh','.cjs'] and '__pycache__' not in p.parts)
 for folder in ['docs/latex','docs/report']:
  files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.tex','.bib','.sty','.bst','.pdf'])
 files.extend(p for p in (ROOT/'docs/presentation').rglob('*') if p.is_file() and p.suffix in ['.pptx','.pdf','.md','.json','.png'])
 files.extend(p for p in (ROOT/'assets/illustrations').glob('*') if p.suffix in ['.png','.json','.md'])
 for n in ['configs/models.example.json','data/provenance.json','data/manifest.json','data/manifest.csv','data/questions.public.json','data/private/source_plan.json','data/private/questions.json','data/private/taxonomy.json','results/report.md','results/predictions.csv','results/metrics.json','results/question_audit.json','results/data_validation.json','results/taxonomy_audit.json','results/bioclip_audit.json','results/api_probe.json','results/baseline_comparisons.json']:
  if (ROOT/n).exists():files.append(ROOT/n)
 files.extend(p for p in (ROOT/'results/figures').glob('*') if p.suffix in ['.png','.pdf'])
 # Raw API replies have text/status/usage, never input image bytes or credentials.
 snapshot=json.loads((ROOT/'results/metrics.json').read_text());cohort=snapshot['cohort']
 files.extend(ROOT/'runs'/cohort/r['model_key']/(r['task_id']+'.json') for r in snapshot['records'])
 output=ROOT/'submission/species-vision-course.zip'
 with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as archive:
  for p in files:
   b=p.read_bytes()
   if 'runs' in p.relative_to(ROOT).parts and b'data:image/' in b:raise RuntimeError('Original input image bytes found in an API record')
   if p.suffix in ['.json','.py','.md','.txt','.sh','.cjs','.csv','.tex','.bib','.sty','.bst']:
    if key.encode() in b or token.encode() in b:raise RuntimeError('Credential found in proposed public package')
    b=b.replace(str(ROOT).encode(),b'$PROJECT')
   archive.writestr('species-vision-bench/'+str(p.relative_to(ROOT)),b)
 return output
def main():
 os.environ.setdefault('HF_HOME','/tmp/species-vision-hf');os.environ.setdefault('HF_XET_CACHE','/tmp/species-vision-hf/xet')
 from huggingface_hub import HfApi
 p=argparse.ArgumentParser();p.add_argument('--repo',default='HuggingFriends/species-vision-bench-demo');p.add_argument('--token-skill',type=Path,required=True);a=p.parse_args()
 token=re.search(r'hf_[A-Za-z0-9]+',a.token_skill.read_text()).group(0);c=json.loads((ROOT/'configs/models.json').read_text());key=(ROOT/c['api_key_file']).resolve().read_text().strip()
 site=ROOT/'submission/site'
 if not (site/'index.html').exists():raise RuntimeError('Build and validate the site before publishing')
 archive=package(key,token);shutil.copyfile(archive,site/archive.name)
 (site/'README.md').write_text('''---
title: Cross-Taxon Species Recognition
emoji: 🦋
colorFrom: green
colorTo: blue
sdk: static
pinned: false
---

Measured iNaturalist 2017 image species recognition with actual VLM APIs and
fixed pretrained BioCLIP. Independent question formats, taxonomic ranks, source
metadata, raw answers, and explicit progress. Original benchmark photographs
are not redistributed; the dashboard can display user-selected browser-local
images. Introductory figures use separately credited, openly licensed Commons
photographs as illustrations, outside the frozen evaluation set.
''')
 for file in site.rglob('*'):
  if file.is_file():
   if file.suffix.lower() in ['.jpg','.jpeg','.webp']:raise RuntimeError('Original photographs must not be redistributed')
   b=file.read_bytes()
   if key.encode() in b or token.encode() in b:raise RuntimeError('Credential found in publication artifact')
 api=HfApi(endpoint='https://hf-mirror.com',token=token)
 if api.whoami()['name']!=a.repo.split('/')[0]:raise RuntimeError('Unexpected publishing owner')
 api.create_repo(repo_id=a.repo,repo_type='space',space_sdk='static',exist_ok=True)
 final=json.loads((ROOT/'results/metrics.json').read_text())['status']=='complete'
 commit=api.upload_folder(repo_id=a.repo,repo_type='space',folder_path=site,delete_patterns=['overleaf-project-interim.zip'] if final else None,commit_message='Publish measured cross-taxon recognition results')
 receipt={'repo':a.repo,'url':'https://'+a.repo.replace('/','-').lower()+'.static.hf.space/index.html','commit':str(commit),'files':sorted(str(p.relative_to(site)) for p in site.rglob('*') if p.is_file())}
 (ROOT/'results/publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
