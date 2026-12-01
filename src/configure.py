"""Configure a user-owned Responses endpoint without copying private key values."""
from .common import *
import argparse
def main():
 p=argparse.ArgumentParser();p.add_argument('--base-url',required=True);p.add_argument('--key-file',type=Path,required=True);p.add_argument('--models-json',type=Path);a=p.parse_args()
 if not a.key_file.is_file():raise RuntimeError('Private key file does not exist')
 template=ROOT/'configs/models.example.json'
 if not template.exists():template=ROOT/'configs/models.json'
 config=read(template);config['base_url']=a.base_url.rstrip('/');config['api_key_file']=str(a.key_file.resolve())
 if a.models_json:config['models']=read(a.models_json)
 dump(ROOT/'configs/runtime.local.json',config);print('Wrote configs/runtime.local.json; no private key value copied')
if __name__=='__main__':main()
