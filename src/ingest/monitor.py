from pathlib import Path
if Path('artifacts').joinpath('INTENTIONAL_STOP').exists(): raise SystemExit('Intentional prefix stop: ingestion and replay disabled')
from pathlib import Path
import subprocess,sys,time
from src.guard.archive import require_archive
require_archive()
p=Path(r'C:\spend-it-right\data\yt_metadata_en.jsonl.gz')
while p.stat().st_size<13636127630:
    before=p.stat().st_size
    time.sleep(60)
    if p.stat().st_size==before:
        print('Transfer stalled. Check curl before resuming.',flush=True)
        sys.exit(1)
subprocess.run([sys.executable,'-m','src.ingest.download'],check=True)
subprocess.run([sys.executable,'-u','-m','src.ingest.prepare_youniverse'],check=True)

