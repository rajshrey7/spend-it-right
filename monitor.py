from pathlib import Path
if Path(__file__).resolve().with_name('artifacts').joinpath('INTENTIONAL_STOP').exists(): raise SystemExit('Intentional prefix stop: ingestion and replay disabled')
from pathlib import Path
import subprocess,sys,time
p=Path(r'C:\spend-it-right\data\yt_metadata_en.jsonl.gz')
while p.stat().st_size<13636127630:
    before=p.stat().st_size
    time.sleep(60)
    if p.stat().st_size==before:
        print('Transfer stalled. Check curl before resuming.',flush=True)
        sys.exit(1)
subprocess.run([sys.executable,'download.py'],check=True)
subprocess.run([sys.executable,'-u','prepare_youniverse.py'],check=True)

