import unittest,sqlite3
from src.ingest.acceptance import audit
from src.ingest.rules import cfg

class Acceptance(unittest.TestCase):
    def test_thresholds(self):
        db=sqlite3.connect(':memory:')
        db.executescript('create table creators(ch integer,band integer);create table posts(ch integer,id integer,d text,title text,tags text);')
        db.executemany('insert into creators values(?,?)',[(i,i%3) for i in range(300)])
        dates=['2018-05-01']*25+[str(__import__('datetime').date.fromisoformat(d)-__import__('datetime').timedelta(days=1)) for d in cfg['tuning'] for _ in range(3)]
        db.executemany('insert into posts values(?,?,?,?,?)',((i,j,d,'gaming' if i<100 else 'travel','') for i in range(300) for j,d in enumerate(dates)))
        checks,stats=audit(db)
        self.assertTrue(all(checks.values()),stats)
        db.execute("delete from posts where ch=0 and id=25")
        db.execute("update posts set d='2019-06-10' where ch=0 and id=26")
        db.execute("update posts set d='2019-05-01' where ch=1 and id<25")
        db.execute('update creators set band=0 where band=2')
        checks,stats=audit(db)
        for k in ('posts','history','bands','2019-06-10'):
            self.assertFalse(checks[k],stats)
        self.assertEqual(stats['preliminary_eligible']['2019-06-10'],99)
        db.execute('delete from creators where ch=299')
        self.assertFalse(audit(db)[0]['creators'])
