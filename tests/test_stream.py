import unittest,gzip,tempfile,json
from pathlib import Path
from src.ingest.prepare_youniverse import stream
class StreamTests(unittest.TestCase):
    def test_cutoff(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'fixture.gz'
            with gzip.open(path,'wt') as f:
                for day in ['2019-08-05','2019-08-04','2019-09-29']:
                    print(json.dumps(dict(upload_date=day)),file=f)
            self.assertEqual(list(stream(path)),[dict(upload_date='2019-08-04')])
