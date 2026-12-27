import gzip,json,hashlib,subprocess,shutil
from pathlib import Path
from src.guard.archive import require_archive
require_archive()
root=Path(r"C:\spend-it-right\data")
root.mkdir(parents=True,exist_ok=True)
for name,size,digest in [('df_channels_en.tsv.gz',5960728,'aa4d90892aeaae40089b5825c87607c8'),('yt_metadata_en.jsonl.gz',13636127630,'0514b2ee52ffaa2c9c27c539038feb60')]:
 p=root/name
 have=p.stat().st_size if p.exists() else 0
 free=shutil.disk_usage(root).free
 print(name,size,have,free,flush=True)
 if free<size-have: raise SystemExit('Insufficient space')
 if have<size:
  subprocess.run(['curl.exe','-fsSL','--retry','3','-C','-','-o',str(p),'https://zenodo.org/records/4650046/files/'+name+'?download=1'],check=True)
 with p.open('rb') as f:
  if p.stat().st_size!=size or hashlib.file_digest(f,'md5').hexdigest()!=digest: raise SystemExit('Checksum failed')
 print('Verified',name,flush=True)
