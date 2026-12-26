import unittest,tempfile,csv
from pathlib import Path
from eval.validation.brief_review import evaluate,load,fields,blind,read_rows
class HumanReview(unittest.TestCase):
    def test_blind_file(self):
        self.assertEqual(evaluate([])['titles'],200)
        cols,rows=read_rows(blind)
        self.assertEqual(len(cols),3)
        groups=[{k for k,_,_ in rows if int(k[0],16)%2==n} for n in (0,1)]
        self.assertTrue(groups[0].isdisjoint(groups[1]))
    def test_synthetic_only(self):
        source=(['alias','title','tags'],[['abc','fixture','']]*200)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'example.csv'
            for val in ['','2','0']:
                with p.open('w',newline='') as f:
                    w=csv.writer(f);w.writerow(source[0]+fields)
                    w.writerows(row+[val,'1'] for row in source[1])
                if val=='0':self.assertEqual(len(load(p,source)),200)
                else:
                    with self.assertRaises(ValueError):load(p,source)
