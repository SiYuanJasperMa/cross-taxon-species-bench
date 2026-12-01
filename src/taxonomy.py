"""Freeze GBIF hierarchy and name aliases; never ask evaluated models to grade."""
from .common import *
import argparse,concurrent.futures,re,time
import requests
API='https://api.gbif.org/v1'
def request(url,params=None):
 error=None
 for attempt in range(3):
  try:
   r=requests.get(url,params=params,timeout=(8,25))
   if r.status_code==429:time.sleep(3*(attempt+1));continue
   r.raise_for_status();return r.json()
  except Exception as e:
   error=e
   if attempt<2:time.sleep(attempt+1)
 raise RuntimeError(str(error)[:300])
def canonical(record):
 name=record.get('canonicalName')
 if name:return name
 words=record.get('scientificName','').split()
 return ' '.join(words[:2])
def inat_lineage(name):
 search=request('https://api.inaturalist.org/v1/taxa',{'q':name,'rank':'species','per_page':10})
 exact=[r for r in search.get('results',[]) if r.get('name','').casefold()==name.casefold() and r.get('rank')=='species' and r.get('is_active')]
 if len(exact)!=1:raise ValueError('iNaturalist fallback did not find one exact active species')
 taxon=request('https://api.inaturalist.org/v1/taxa/'+str(exact[0]['id']))['results'][0]
 ranks={r['rank']:r['name'] for r in taxon.get('ancestors',[])}
 if not all(ranks.get(rank) for rank in ['genus','family','order']):raise ValueError('iNaturalist fallback also lacks requested ranks')
 return ranks,taxon
def resolve(category):
 name=category['name'];key=hashlib.sha256(name.encode()).hexdigest()[:20];path=ROOT/'data/raw/taxonomy_cache'/f'{key}.json'
 if path.exists():return read(path)
 try:
  matched=request(API+'/species/match',{'name':name,'strict':'true','verbose':'false'})
  if matched.get('matchType')!='EXACT' or matched.get('confidence',0)<95:raise ValueError('No strict high-confidence name match')
  accepted=matched
  if matched.get('status')=='SYNONYM' and matched.get('acceptedUsageKey'):
   accepted=request(API+'/species/'+str(matched['acceptedUsageKey']))
  if accepted.get('rank')!='SPECIES':raise ValueError('Resolved rank is not SPECIES')
  rank_source='GBIF';inat_record=None
  if not all(accepted.get(rank) for rank in ['genus','family','order']):
   ranks,inat_record=inat_lineage(canonical(accepted));accepted=accepted.copy()
   for rank in ['genus','family','order']:accepted[rank]=ranks[rank]
   rank_source='iNaturalist exact species ancestors (GBIF leaves an intermediate rank unassigned)'
  normalized=canonical(accepted)
  if not re.fullmatch(r'[A-Z][a-zA-Z-]+ [a-zA-Z-]+',normalized):raise ValueError('Accepted name is not a binomial')
  value={'original_name':name,'species':normalized,'genus':accepted['genus'],'family':accepted['family'],'order':accepted['order'],'class':accepted.get('class'),'phylum':accepted.get('phylum'),'kingdom':accepted.get('kingdom'),'gbif_key':accepted.get('key',accepted.get('usageKey')),'group':category['supercategory'],'status':'resolved','original_category_id':category['id'],'aliases':list(dict.fromkeys([name,canonical(matched),normalized])),'match_url':API+'/species/match?name='+requests.utils.quote(name)+'&strict=true','raw_match':matched,'raw_accepted':accepted}
  value['rank_source']=rank_source
  if inat_record is not None:value['inat_taxon_url']='https://www.inaturalist.org/taxa/'+str(inat_record['id']);value['raw_inat_taxon']=inat_record
  dump(path,value);return value
 except Exception as e:return {'original_name':name,'original_category_id':category['id'],'group':category['supercategory'],'status':'unresolved','error':type(e).__name__+': '+str(e)}
def names_for_target(row):
 key=row['gbif_key'];path=ROOT/'data/raw/taxonomy_cache'/f'aliases-{key}.json'
 if path.exists():return read(path)
 result={'scientific_aliases':[],'common_names':[],'source_urls':[],'errors':[]}
 for suffix in ['synonyms','vernacularNames']:
  url=API+f'/species/{key}/{suffix}'
  try:
   data=request(url,{'limit':1000});result['source_urls'].append(url)
   for value in data.get('results',[]):
    if suffix=='synonyms' and value.get('rank')=='SPECIES':result['scientific_aliases'].append(canonical(value))
    if suffix=='vernacularNames' and value.get('language') in ['eng','en']:result['common_names'].append(value['vernacularName'])
  except Exception as e:result['errors'].append(str(e))
 dump(path,result);return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=6);p.add_argument('--pool-per-group',type=int,default=100);a=p.parse_args()
 plan=read(ROOT/'data/private/source_plan.json');source=read(ROOT/'data/raw/val2017.json');by={c['id']:c for c in source['categories']}
 targets=[by[s['category_id']] for s in plan['species']];genera={s['name'].split()[0] for s in targets}
 pool={s['id']:s for s in targets}
 for c in source['categories']:
  if c['supercategory'] in GROUPS and c['name'].split()[0] in genera and len(c['name'].split())==2:pool[c['id']]=c
 for group in GROUPS:
  candidates=[c for c in source['categories'] if c['supercategory']==group and re.fullmatch(r'[A-Z][a-zA-Z-]+ [a-zA-Z-]+',c['name'])]
  rng('taxonomy-pool:'+group).shuffle(candidates)
  for c in candidates[:a.pool_per_group]:pool[c['id']]=c
 rows=[];ordered=targets+[c for c in sorted(pool.values(),key=lambda x:x['id']) if c['id'] not in {s['id'] for s in targets}]
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as ex:
  for row in ex.map(resolve,ordered):
   rows.append(row)
   if len(rows)%50==0:print('taxonomy',len(rows),'/',len(ordered),'resolved',sum(r['status']=='resolved' for r in rows),flush=True)
  resolved={r['original_category_id']:r for r in rows if r['status']=='resolved'}
  missing=[s['id'] for s in targets if s['id'] not in resolved]
  for category in targets:
   if category['id'] in resolved:
    r=resolved[category['id']];extra=names_for_target(r);r['aliases']=list(dict.fromkeys(r['aliases']+extra['scientific_aliases']));r['common_names']=extra['common_names'];r['alias_sources']=extra['source_urls'];r['alias_errors']=extra['errors']
 output={'source':'GBIF strict species-name matches and accepted-name records','source_api':API,'scope':'All target species, all available same-genus species, and 100 seeded species per clade; a larger official iNaturalist 2017 distractor pool than the 60 targets','pool_seed':SEED,'records':rows,'target_mapping_failures':missing}
 dump(ROOT/'data/private/taxonomy.json',output);dump(ROOT/'results/taxonomy_audit.json',{'planned':len(rows),'resolved':sum(r['status']=='resolved' for r in rows),'target_mapping_failures':missing,'source_api':API,'unresolved':[{k:v for k,v in r.items() if k!='raw_match'} for r in rows if r['status']!='resolved']})
 if missing:raise RuntimeError('Target taxonomic mappings require review: '+str(missing))
 print('Taxonomy ready:',len(rows),'records',flush=True)
if __name__=='__main__':main()
