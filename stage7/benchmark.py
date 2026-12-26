"""Warmed local HTTP measurements. Include preview and confirmation, excluding user think time."""
from stage7.app import *
from stage7.replay import dump
from threading import Thread
from urllib.request import Request,urlopen
import numpy as np,os
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    assert os.getenv('LIVE_LLM')!='1'
    server=ThreadingHTTPServer(('127.0.0.1',0),Quiet)
    Thread(target=server.serve_forever,daemon=True).start()
    def post(**obj):
        req=Request('http://127.0.0.1:'+str(server.server_port)+'/api',json.dumps(obj).encode(),{'Content-Type':'application/json','Host':'127.0.0.1:8077'})
        with urlopen(req) as resp:return json.load(resp)
    results={}
    for mode in ('cache','offline'):
        runs=[]
        for ds in pools:
            for op in ('brief','edit'):
                for amount in (6,10):
                    text=('Acme gaming headset ' if op=='brief' else 'budget ')+str(amount)+' lakh'
                    begin=time.perf_counter()
                    preview=post(op=op,date=ds,text=text,version='' if op=='brief' else saved[16-amount])
                    result=post(op='solve',ticket=preview['ticket'])
                    elapsed=time.perf_counter()-begin
                    if op=='brief':
                        if amount==6:saved={}
                        saved[amount]=result['version']
                    events=preview['calls']+result['calls']
                    assert all(e['mode']==mode for e in events)
                    runs.append(dict(date=ds,operation=op,lakh=amount,seconds=elapsed,calls=len(events)))
        result={}
        for op,limit in [('brief',10),('edit',5)]:
            times=[r['seconds'] for r in runs if r['operation']==op]
            result[op]=dict(median=np.median(times),p95=np.quantile(times,.95),maximum=max(times),breaches=sum(t>=limit for t in times))
        print(mode,result,flush=True)
        results[mode]=dict(summary=result,samples=runs)
        from stage7.app import handle as original
        import stage7.app as app
        app.handle=lambda data:original(data,offline=True)
    server.shutdown();server.server_close()
    dump('latency.json',results)
if __name__=='__main__':run()
