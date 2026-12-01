"""Preselect source candidates before observing evaluated model outputs."""
from collections import defaultdict,Counter
from .common import *
import argparse,re
def main():
 p=argparse.ArgumentParser();p.add_argument('--species-per-group',type=int,default=6);a=p.parse_args()
 target=ROOT/'data/private/source_plan.json'
 if target.exists():print('Reuse preselected source plan');return
 source=read(ROOT/'data/raw/val2017.json');cats={c['id']:c for c in source['categories']};images={im['id']:im for im in source['images']};by=defaultdict(list)
 for annotation in source['annotations']:
  im=images[annotation['image_id']];c=cats[annotation['category_id']]
  if c['supercategory'] in GROUPS:by[c['id']].append(im)
 selected=[];rejected=[]
 for group in GROUPS:
  options=[]
  for c in sorted(cats.values(),key=lambda x:x['id']):
   if c['supercategory']!=group:continue
   if not re.fullmatch(r'[A-Z][a-zA-Z-]+ [a-zA-Z-]+',c['name']):
    rejected.append({'category_id':c['id'],'reason':'Label is not an unambiguous binomial species name'});continue
   ims=[im for im in by[c['id']] if min(im['width'],im['height'])>=300 and max(im['width'],im['height'])/min(im['width'],im['height'])<=3]
   unique={}
   for im in sorted(ims,key=lambda x:x['id']):unique.setdefault(im['rights_holder'],im)
   if len(unique)<5:
    rejected.append({'category_id':c['id'],'reason':'Fewer than five eligible images with different credited photographers'});continue
   options.append((c,unique))
  if len(options)<a.species_per_group:raise RuntimeError('Insufficient candidates in '+group)
  for c,unique in options[:a.species_per_group]:
   pool=list(unique.values());rng('photos:'+str(c['id'])).shuffle(pool)
   selected.append({'category_id':c['id'],'original_species':c['name'],'group':group,'primary_images':pool[:5],'reserve_images':pool[5:8]})
 rows=[]
 for s in selected:
  for im in s['primary_images']:
   case_id=f'IMG-{len(rows)+1:04d}'
   rows.append({'case_id':case_id,'category_id':s['category_id'],'original_species':s['original_species'],'group':s['group'],'image_id':im['id'],'source_file_name':im['file_name'],'rights_holder':im['rights_holder'],'license':next(x for x in source['licenses'] if x['id']==im['license']),'width':im['width'],'height':im['height'],'image_file':f'data/images/{case_id}.jpg','human_review':'not_required_by_user','observation_id':None,'observation_dedup':'Original 2017 metadata does not expose observation IDs; distinct credited photographers enforced per species'})
 plan={'protocol':'cross-taxon-vision-v1','seed':SEED,'source':'Official iNaturalist 2017 validation','annotation_sha256':digest(ROOT/'data/raw/val2017.json'),'source_archive':'https://ml-inat-competition-datasets.s3.amazonaws.com/2017/train_val_images.tar.gz','selection':'First six eligible binomial species per clade in official category-ID order, then seeded selection of five images with different credited photographers. Archive availability sample; fixed before model outputs. Automatic dimensional screening only. User waived additional human image screening; score all selected images against official labels.','species':selected,'cases':rows,'rejected_candidates':rejected,'source_counts':{'categories':len(cats),'validation_images':len(images)},'public_image_redistribution':False,'state':'source_preselected_official_labels_no_extra_human_review'}
 dump(target,plan);print('Frozen',len(selected),'species,',len(rows),'primary images;',sum(len(s['reserve_images']) for s in selected),'reserves. Highest category ID:',max(s['category_id'] for s in selected))
 dump(ROOT/'results/data_plan.json',{'protocol':plan['protocol'],'selection':plan['selection'],'source_counts':plan['source_counts'],'clades':dict(Counter(r['group'] for r in rows)),'human_review_required':False,'human_review_complete':None,'single_image_answerability_independently_verified':False,'images_downloaded':0})
if __name__=='__main__':main()
