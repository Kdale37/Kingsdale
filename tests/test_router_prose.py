import sys, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import benchmark as b
import router_prose as router

class TestRouter(unittest.TestCase):
    def test_scoped_generation(self):
        c=b.read_json(b.ROOT/'data/catalog.json')
        r=b.read_json(b.ROOT/'data/results.json')
        m=next(x for x in c['models'] if x.get('hf_id')=='CohereLabs/aya-expanse-32b')
        r['runs']=[x for x in r['runs'] if x['model_id']!=m['id']]
        slug=router.SLUGS[m['hf_id']]
        def api(url,payload=None,key=None):
            if url.endswith('/models'):
                return {'data':[{'id':slug,'supported_parameters':['temperature']}]}
            if url.endswith('/endpoints'):
                return {'data':{'endpoints':[{'provider_name':'DeepInfra','pricing':{'prompt':'.000001','completion':'.000002'}}]}}
            self.assertEqual(payload['model'],slug)
            self.assertEqual(payload['temperature'],.8)
            self.assertEqual(key,'fixture')
            return {'provider':'DeepInfra','usage':{'cost':.001},'choices':[{'message':{'content':'En prøve.'},'finish_reason':'stop'}]}
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ',OPENROUTER_API_KEY='fixture'):
            args=SimpleNamespace(results=Path(d)/'r.json',catalog=Path(d)/'c.json',backend='openrouter',
                models='missing-10-70B',generation_only=True,budget_dkk=100,usd_dkk_rate=8,retry_failed=True,dry_run=False,repetitions=3)
            b.write_json(args.catalog,c)
            b.write_json(args.results,r)
            b.run(args,api)
            out=b.read_json(args.results)
            self.assertEqual(out['runs'][:-3],r['runs'])
            self.assertEqual(out['planned_model_ids'],[m['id']])
            self.assertFalse(router.select(c,out,api))
