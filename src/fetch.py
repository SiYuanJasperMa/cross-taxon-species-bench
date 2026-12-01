"""Fetch pinned official annotations and optional existing vision weights."""
from .common import *
import argparse,zipfile
import requests
ANN_URL='https://ml-inat-competition-datasets.s3.amazonaws.com/2017/train_val2017.zip'
ANN_MD5='444c835f6459867ad69fcb36478786e7'
BIO_REV='ce901ab3c6a913f9e9ef94ce6d27761069f4f01c'
def download(url,dest):
 dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():return
 temp=dest.with_suffix(dest.suffix+'.download')
 with requests.get(url,stream=True,timeout=(10,60)) as response:
  response.raise_for_status()
  with open(temp,'wb',buffering=1024*1024) as f:
   for chunk in response.iter_content(chunk_size=1024*1024):f.write(chunk)
 temp.replace(dest)
def main():
 p=argparse.ArgumentParser();p.add_argument('--bioclip',action='store_true');a=p.parse_args()
 raw=ROOT/'data/raw';raw.mkdir(parents=True,exist_ok=True);archive=raw/'train_val2017.zip';download(ANN_URL,archive)
 if hashlib.md5(archive.read_bytes()).hexdigest()!=ANN_MD5:raise RuntimeError('Official annotation checksum mismatch')
 with zipfile.ZipFile(archive) as z:
  dest=raw/'val2017.json'
  if not dest.exists():dest.write_bytes(z.read('val2017.json'))
 provenance={'dataset':'iNaturalist 2017 validation','annotation_url':ANN_URL,'annotation_zip_md5':ANN_MD5,'annotation_zip_sha256':digest(archive),'val_json_sha256':digest(dest),'image_archive_url':'https://ml-inat-competition-datasets.s3.amazonaws.com/2017/train_val_images.tar.gz','image_archive_bytes':198765436676,'image_archive_published_md5':'7c784ea5e424efaec655bd392f87301f','complete_image_archive_not_downloaded':True,'source_terms':'https://github.com/visipedia/inat_comp/tree/master/2017#terms-of-use','source_terms_prohibit_image_redistribution':True}
 if a.bioclip:
  weights=raw/'bioclip-model.bin';u=f'https://hf-mirror.com/imageomics/bioclip/resolve/{BIO_REV}/open_clip_pytorch_model.bin';download(u,weights)
  if weights.stat().st_size!=598599013:raise RuntimeError('Unexpected pinned BioCLIP artifact size')
  provenance['bioclip']={'revision':BIO_REV,'url':u,'bytes':weights.stat().st_size,'sha256':digest(weights),'new_training':False}
 dump(ROOT/'data/provenance.json',provenance);print('Official validation annotations checked; optional BioCLIP weights ready' if a.bioclip else 'Official validation annotations checked')
if __name__=='__main__':main()
