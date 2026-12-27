import sqlite3
from src.guard.archive import require_archive
require_archive()
c = sqlite3.connect(r"artifacts\stage1.sqlite")
for (name,) in c.execute("select name from sqlite_master where type='table'"):
    n = c.execute(f'select count(*) from "{name}"').fetchone()[0]
    print(name, n)
    for col in c.execute(f'pragma table_info("{name}")'):
        print("   ", col[1], col[2])
