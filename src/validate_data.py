"""Verify source membership, decoding, dimensions and duplicate content."""
from .common import *
from collections import Counter
import argparse,csv
from PIL import Image
def main():
 p=argparse.ArgumentParser();p.add_argument('--allow-partial',action='store_true');a=p.parse_args();plan=read(ROOT/'data/private/source_plan.json');source=read(ROOT/'data/raw/val2017.json');original={r['id']:r for r in source['images']};annotations={r['image_id']:r['category_id'] for r in source['annotations']};tax=read(ROOT/'data/private/taxonomy.json');by={r['original_category_id']:r for r in tax['records'] if r['status']=='resolved'};seen={};duplicates=[];missing=[];rows=[]
 for row in plan['cases']:
  oid=row['image_id'];expected=original[oid]
  if expected['file_name']!=row['source_file_name'] or annotations[oid]!=row['category_id']:raise RuntimeError('Case does not match official validation annotation')
  path=ROOT/row['image_file'];entry=row.copy();entry.update({k:by[row['category_id']][k] for k in ['species','genus','family','order']});entry['downloaded']=path.exists()
  if path.exists():
   with Image.open(path) as im:im.verify()
   with Image.open(path) as im:
    if im.size!=(expected['width'],expected['height']):raise RuntimeError('Image dimensions differ from the official source')
   sha=digest(path);entry['sha256']=sha
   if sha in seen:duplicates.append([seen[sha],row['case_id']])
   seen[sha]=row['case_id']
  else:missing.append(row['case_id']);entry['sha256']=None
  rows.append(entry)
 counts=Counter(r['group'] for r in rows);species=Counter(r['category_id'] for r in rows)
 if len(rows)!=300 or len(species)!=60 or set(species.values())!={5} or any(counts[g]!=30 for g in GROUPS):raise RuntimeError('Dataset balance contract failed')
 for sid in species:
  if len({r['rights_holder'] for r in rows if r['category_id']==sid})!=5:raise RuntimeError('Photographer diversity contract failed')
 dump(ROOT/'data/manifest.json',{'protocol':plan['protocol'],'cases':rows,'selection':plan['selection'],'extra_human_review_required':False})
 audit={'planned_images':300,'downloaded_images':300-len(missing),'clades':dict(counts),'target_species':60,'official_validation_membership_verified':True,'decoded_images_checked':300-len(missing),'duplicate_content_pairs':duplicates,'missing':missing,'additional_human_image_review_required':False,'single_image_answerability_independently_verified':False,'observation_ids_available':False,'distinct_photographers_per_species':True}
 dump(ROOT/'results/data_validation.json',audit)
 status=read(ROOT/'results/data_plan.json');status['images_downloaded']=300-len(missing);dump(ROOT/'results/data_plan.json',status)
 fields=['case_id','group','category_id','species','original_species','genus','family','order','image_id','source_file_name','rights_holder','license_name','license_url','image_file','downloaded','sha256']
 with open(ROOT/'data/manifest.csv','w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader()
  for r in rows:
   row={k:r.get(k) for k in fields};row['license_name']=r['license']['name'];row['license_url']=r['license']['url'];writer.writerow(row)
 print('Verified official membership:',300,'; decoded',300-len(missing),'images; duplicates',len(duplicates))
 if (missing or duplicates) and not a.allow_partial:raise RuntimeError('Data is not yet complete or unique')
if __name__=='__main__':main()
