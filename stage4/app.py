"""Local-only plan preview. python -m stage4.app"""
import json,time
from datetime import date
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from stage4.planner import load,allocate,eligible,briefs,dates

def request_plan(payload,people,states):
    started=time.perf_counter()
    day=date.fromisoformat(payload['date'])
    if day not in dates:raise ValueError('Choose a listed tuning date.')
    budget=payload['budget']
    brief={key:[w.strip() for w in payload[key].split(',') if w.strip()] for key in ('topic','avoid')}
    blocked=set(payload['exclude'].replace(',',' ').split())
    if blocked-set(people):raise ValueError('Unknown excluded channel ID. Check the spelling.')
    pool=eligible(states[day],brief)
    result=dict(date=str(day),status='PROVISIONAL',budget=budget,eligible=len(set(pool)-blocked),excluded=sorted(blocked),brief=brief,question='Can we treat 29 Oct to 23 Nov 2019 as a single collection date? Pending.',coverage='16.715% channel prefix, file-order bias and unknown legacy skip counts.')
    try:
        result['usual']=allocate(pool,people,budget,blocked)
        result['followers']=allocate(pool,people,budget,blocked,'followers')
    except ValueError as e:
        result['error']=str(e)
        return result
    items=result['usual']['items']
    chosen={r['ch'] for r in items}
    rejected=sorted((x for x in pool if x not in chosen and x not in blocked),key=lambda x:(-pool[x]['scores'][0],x))
    result['alternatives']=rejected
    force=payload.get('force','')
    if force:
        if force not in rejected:raise ValueError('Choose a current unselected creator.')
        try:
            alt=allocate(pool,people,budget,blocked,force=force)
            loss=result['usual']['score']-alt['score']
            removed=sorted(chosen-{r['ch'] for r in alt['items']})
            result['why']=f"{force} needs ₹{people[force][1]:,} per post. Requiring inclusion reduces risk-adjusted value by {loss:,.2f}. Creators leaving: {', '.join(removed) or 'none'}. Revised spend ₹{alt['spent']:,}."
        except ValueError as e:result['why']=str(e)
    result['elapsed_seconds']=round(time.perf_counter()-started,3)
    return result

class Handler(BaseHTTPRequestHandler):
    def respond(self,obj,code=200):
        html=isinstance(obj,bytes)
        raw=obj if html else json.dumps(obj,allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.path=='/':self.respond(Path('stage4/index.html').read_bytes())
        elif self.path=='/settings':self.respond(dict(briefs=briefs,dates=list(map(str,dates))))
        else:self.send_error(404)
    def do_POST(self):
        if self.path!='/plan' or self.headers.get('Content-Type')!='application/json' or self.headers.get('Host')!='127.0.0.1:8765':
            self.send_error(403)
            return
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=16384:raise ValueError('Invalid brief size')
            self.respond(request_plan(json.loads(self.rfile.read(size)),self.server.people,self.server.states))
        except (ValueError,KeyError,TypeError,AttributeError) as err:
            self.respond({'error':str(err)},400)

if __name__=='__main__':
    print('Checking the frozen split and preparing date histories...',flush=True)
    people,states,_=load()
    with HTTPServer(('127.0.0.1',8765),Handler) as server:
        server.people=people
        server.states=states
        print('Ready at http://127.0.0.1:8765',flush=True)
        server.serve_forever()
