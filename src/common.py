"""Shared paths, deterministic randomness, and atomic JSON artifacts."""
from pathlib import Path
import hashlib,json,os,random
ROOT=Path(__file__).resolve().parents[1]
GROUPS=['Plantae','Insecta','Aves','Reptilia','Mammalia','Fungi','Amphibia','Mollusca','Arachnida','Actinopterygii']
GROUP_CN=dict(zip(GROUPS,['植物','昆虫','鸟类','爬行动物','哺乳动物','真菌','两栖动物','软体动物','蛛形类','辐鳍鱼类']))
SEED=20261201
def dump(path,value):
 p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);temp=p.with_suffix(p.suffix+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');os.replace(temp,p)
def read(path):return json.loads(Path(path).read_text())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def rng(key):return random.Random(int(hashlib.sha256((str(SEED)+':'+key).encode()).hexdigest()[:16],16))
