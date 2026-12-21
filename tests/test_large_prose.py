import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import benchmark as b
import large_prose as l

class LargeTest(unittest.TestCase):
    def test_limit_carries_over(self):
        r={'budget':{'spent_usd':'0.2','reserved_usd':'0.1'}}
        for i in range(2):
            budget=b.Budget(r,lambda:None)
            l.cap(r,budget)
            if i==0:
                budget.reserve(b.dec('.625'))
            with self.assertRaises(b.SetupError):
                budget.reserve(b.dec('.0001'))

    def test_modes(self):
        def api(url):
            if url.endswith('/models'):
                return {'data':[{'id':x[0]} for x in l.MODELS]}
            return {'data':{'endpoints':[{'provider_name':'DeepInfra','pricing':{'prompt':'.000001','completion':'.000002'}}]}}
        c={'models':[]}
        models=l.select(c,{},api)
        self.assertEqual(len(models),9)
        self.assertEqual(len(l.select(c,{},api)),9)
        self.assertEqual(len(c['models']),9)
        for m in models:
            p={'reasoning':{'enabled':True}}
            l.configure(p,m)
            if m['thinking_mode']=='default':
                self.assertNotIn('reasoning',p)
            else:
                self.assertFalse(p['reasoning']['enabled'])
