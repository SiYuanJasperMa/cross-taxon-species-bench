"""Publish frozen definitions and exact final replies, never original image bytes."""
from pathlib import Path
import argparse,json,os,re,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1]
def main():
 os.environ.setdefault('HF_HOME','/tmp/species-vision-hf');os.environ.setdefault('HF_XET_CACHE','/tmp/species-vision-hf/xet')
 from huggingface_hub import HfApi
 p=argparse.ArgumentParser();p.add_argument('--repo',default='HuggingFriends/inat2017-cross-taxon-300');p.add_argument('--cohort',default='vision-v1.0');p.add_argument('--token-skill',type=Path,required=True);a=p.parse_args()
 token=re.search(r'hf_[A-Za-z0-9]+',a.token_skill.read_text()).group(0);folder=ROOT/'submission/hf-dataset';benchmark=folder/'benchmark';benchmark.mkdir(parents=True,exist_ok=True)
 mapping={'source_plan.json':'data/private/source_plan.json','taxonomy.json':'data/private/taxonomy.json','questions.json':'data/private/questions.json','questions.public.json':'data/questions.public.json','benchmark-v1.0.lock.json':'configs/benchmark-v1.0.lock.json','provenance.json':'data/provenance.json'}
 for name,source in mapping.items():shutil.copyfile(ROOT/source,benchmark/name)
 plan=json.loads((ROOT/'data/private/source_plan.json').read_text());taxonomy=json.loads((ROOT/'data/private/taxonomy.json').read_text());by={r['original_category_id']:r for r in taxonomy['records'] if r['status']=='resolved'}
 rows=[]
 for r in plan['cases']:
  t=by[r['category_id']];rows.append({'case_id':r['case_id'],'group':r['group'],'category_id':r['category_id'],'species':t['species'],'original_species':r['original_species'],'genus':t['genus'],'family':t['family'],'order':t['order'],'source_split':'validation','source_image_id':r['image_id'],'source_file_name':r['source_file_name'],'source_archive':plan['source_archive'],'rights_holder':r['rights_holder'],'license_name':r['license']['name'],'license_url':r['license']['url'],'width':r['width'],'height':r['height'],'extra_human_review_required':False})
 (folder/'cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
 questions=json.loads((ROOT/'data/private/questions.json').read_text())['tasks'];(folder/'questions.jsonl').write_text(''.join(json.dumps(q,ensure_ascii=False)+'\n' for q in questions))
 outputs=folder/'outputs';outputs.mkdir(exist_ok=True);counts={}
 for model in ['gpt61sol','deepseek','gpt56sol','glm54','seed21','bioclip']:
  records=[]
  for file in sorted((ROOT/'runs'/a.cohort/model).glob('*.json')):
   r=json.loads(file.read_text());records.append({k:r.get(k) for k in ['protocol','task_id','case_id','block','rank','kind','model_key','model','status','text','runtime_s','usage','attempts','input_image_sha256','input_prompt_sha256','api_cost']})
  counts[model]={'saved':len(records),'planned':1600,'completed':sum(r['status']=='completed' for r in records)}
  if records:(outputs/(model+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
 result_dir=folder/'results';result_dir.mkdir(exist_ok=True)
 for name in ['metrics.json','paired_comparisons.json','cohort_audit.json','data_validation.json','baseline_comparisons.json']:
  if (ROOT/'results'/name).exists():shutil.copyfile(ROOT/'results'/name,result_dir/name)
 status={'benchmark_version':'v1.0','stimulus_definitions_frozen':True,'images_planned':300,'species':60,'clades':10,'questions_per_model':1600,'results_complete':all(v['completed']==1600 for v in counts.values()),'coverage':counts,'image_bytes_redistributed':False}
 (folder/'status.json').write_text(json.dumps(status,indent=2)+'\n')
 (folder/'README.md').write_text('''---
license: other
task_categories:
- image-classification
language:
- en
- zh
tags:
- biology
- inaturalist
- species-identification
- benchmark
- vision-language-models
size_categories:
- n<1K
configs:
- config_name: cases
  data_files:
  - split: validation
    path: cases.jsonl
- config_name: questions
  data_files:
  - split: evaluation
    path: questions.jsonl
---

# iNaturalist 2017 Cross-Taxon 300

Frozen coursework benchmark: 300 official validation photo IDs, 60 species,
10 biological supercategories. Each model receives 1,200 independent species
questions (free name; nested 2/4/8 choices) and 400 four-choice rank questions
(species/genus/family/order on 100 balanced photos).

`benchmark/` contains immutable stimulus definitions, taxonomy/alias snapshots,
the exact answer keys and a version lock. `outputs/` contains exact final model
replies and measured usage/status, updated as evaluations complete. Read
`status.json` before treating a partial matrix as final. Models are GPT-6.1-Sol,
GPT-5.6-Sol, DeepSeek-V4.1-Flash, GLM-5.4 and Seed-2.1-Pro-0915 through TRAEX;
fixed pretrained BioCLIP is a non-generative baseline. No new weights are trained.

## Image access and terms

The original dataset terms explicitly say “You will NOT distribute the above
images.” Therefore this repository does **not** contain original photographs or
an image-byte feature. It publishes image identities, scientific labels,
attribution, source paths, questions and responses. Fetch the selected JPEGs
from the official release with the code repository's byte-exact selective
archive extractor; source image licenses and terms continue to apply.

Source: https://github.com/visipedia/inat_comp/tree/master/2017
Official archive: https://ml-inat-competition-datasets.s3.amazonaws.com/2017/train_val_images.tar.gz
Code: https://github.com/SiYuanJasperMa/cross-taxon-species-bench

The user waived additional human image answerability screening. Official labels
are used directly, all preselected samples are retained, and no photo is removed
because a tested model was wrong. Public-photo pretraining overlap is not ruled
out. This is a convenience subset, not a full-dataset or unseen-species ranking.
Location and date provenance are not supplied to models or redistributed here.

References: https://arxiv.org/abs/1707.06642 ;
https://arxiv.org/abs/2603.27033 ; https://huggingface.co/imageomics/bioclip .
''')
 secrets=[token]
 for file in [Path('/tmp/species-vision-github.token'),Path('/tmp/species-vision-overleaf.token'),ROOT/'experiments/traex_proxy/local.key']:
  if file.exists():secrets.append(file.read_text().strip())
 for file in folder.rglob('*'):
  if file.is_file():
   if file.suffix not in ['.json','.jsonl','.md']:raise RuntimeError('Unexpected public dataset file type')
   b=file.read_bytes()
   if any(s.encode() in b for s in secrets if s):raise RuntimeError('Credential detected in publication data')
   if b'data:image/' in b:raise RuntimeError('Input image bytes detected in publication data')
 api=HfApi(endpoint='https://hf-mirror.com',token=token)
 if api.whoami()['name']!=a.repo.split('/')[0]:raise RuntimeError('Unexpected publishing owner')
 api.create_repo(repo_id=a.repo,repo_type='dataset',private=False,exist_ok=True)
 info=api.repo_info(repo_id=a.repo,repo_type='dataset')
 if info.private:raise RuntimeError('Existing dataset is private; no unrelated visibility changed')
 commit=api.upload_folder(repo_id=a.repo,repo_type='dataset',folder_path=folder,commit_message='Publish fixed v1.0 stimuli and measured model replies')
 tags={t.name for t in api.list_repo_refs(a.repo,repo_type='dataset').tags}
 if 'stimuli-v1.0' not in tags:api.create_tag(a.repo,tag='stimuli-v1.0',repo_type='dataset',revision=commit.oid,tag_message='Frozen 300-photo identities and 1600-question definitions')
 receipt={'repo':a.repo,'url':'https://huggingface.co/datasets/'+a.repo,'commit':str(commit),'definition_tag':'stimuli-v1.0','public':True,'coverage':counts,'original_images_redistributed':False};(ROOT/'results/hf_dataset_publication.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
