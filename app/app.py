"""Single-process campaign review service using verified development snapshots."""
import os
from urllib.parse import urlsplit
from src.planner.plan import *
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from secrets import token_urlsafe
from threading import Lock
from copy import deepcopy

from decimal import Decimal
from src.llm.adapter import Spend, INTERACTIVE_SECONDS
from src.llm.conversation import answer as respond, confirm_changes
from app import runtime
budgets={}
from app.scenarios import changes,apply_change,metrics

def update_cost(p,events):
    p['calls'].extend(events)
    amounts=[e['incremental_usd'] for e in p['calls']]
    p['llm_cost_usd']=None if None in amounts else str(sum(map(Decimal,amounts),Decimal(0)))

versions={}
pending={}
mutex=Lock()


def workspace(p):
    """Project only selected development evidence and existing solver alternatives."""
    ds = p['date']
    pool, details = pools[ds], snapshots()[ds]['details']
    signals = runtime.signals().get(ds,{})
    keywords = [(word, pattern([word])) for word in p['brief']['topics']]
    p['intelligence'] = {}
    for ch, *_ in p['items']:
        row, history = pool[ch], details[ch]
        # Slot totals include publication probability. The conditional median
        # comes directly from the frozen log-scale location, never the mean.
        first = history['prob'][0]
        p['intelligence'][ch] = dict(
            probability=history['prob'], usual=history['usual'],
            q10=row['low'][0]/first if first else None,
            q50=max(0., history['location']-1),
            q90=row['upper'][0]/first if first else None,
            trend=row['trend'], distrust=row['distrust'],
            signal=signals.get(ch, 'Signal unavailable'),
            matches=[word for word, rx in keywords if any(rx.search(t) for t in row['texts'])])
    receipts = runtime.receipts()
    for decision in p['ledger']:
        # Keep the original provider latency distinct from this replay's cost.
        for call in decision['calls']:
            if call['mode'] == 'cache' and not call['error'] and call['key'] in receipts:
                decision['recorded'] = receipts[call['key']]
        # 'without' already holds the exact one-ruling relaxation. Keep every
        # other ruling fixed and use cumulative forecasts for its slot counts.
        order = decision['without']
        spend = {k: pool[k]['person'][1]*n for k, n in order.items()}
        decision['alternative'] = dict(
            spent=sum(spend.values()),
            expected=sum(pool[k]['expected'][n-1] for k, n in order.items()),
            exposure=sum(v*pool[k]['distrust'] for k, v in spend.items())/sum(spend.values()))


def remember(store,key,value,spend=None):
    # Limit the lifetime of abandoned previews and old receipts on a shared host.
    with mutex:
        if len(store)>=256:
            old=next(iter(store))
            store.pop(old)
            if store is versions:budgets.pop(old,None)
        if store is versions:budgets[key]=spend
        store[key]=value


def same_origin(host,origin):
    if not host:
        return False
    if origin is None:
        return True
    parsed=urlsplit(origin)
    return parsed.scheme in ('http','https') and parsed.netloc.lower()==host.lower()


def handle(data,offline=False,*,recording=False):
    op=data['op']
    # Reserve time for the exact solver. Only the CLI opts into collection.
    started=time.monotonic()
    a=Adapter(offline=offline,recording=recording,budget_seconds=INTERACTIVE_SECONDS.get(op,2.5))
    topic_review=None
    if op=='start':return dict(note=NOTE,dates=list(pools))
    if op=='brief':
        spend=None if recording else Spend(os.getenv('LLM_PLAN_USD','0.01'))
        a.spend=spend
        state=dict(ds=data['date'],brief=parse(data['text'],a),limits=LIMITS.copy(),forced=[])
        require(state['ds'] in pools)
        topic_review=runtime.review_topics(state,data['text'])
        change=state['brief']
    elif op=='solve':
        with mutex:state,check_calls,spend,preview_seconds=pending.pop(data['ticket'])
        state.pop('rules')
        # Undo reruns the exact solver with the recorded decisions for that version.
        replay=state.pop('replay',None)
        provenance=state.pop('provenance',None)
        if replay is not None:
            from app.scenarios import Replay
            a=Replay(replay)
        trail=state.pop('trail',[])
        description=state.pop('description','Original brief')
        if replay is None and not recording:
            # Subtract preview work, never the time the user spends reviewing it.
            remaining=(5 if trail else 10)-preview_seconds
            # Leave room for the measured cold DP, flip points and HTTP response.
            a.deadline=started+max(0,min(4.5 if trail else 6.5,remaining-(1.6 if trail else 4.9)))
        if replay is None and not recording:a.spend=spend
        p=plan(**state,adapter=a,runtime=runtime)
        workspace(p)
        if provenance:
            for row, prior in zip(p['ledger'], provenance):
                if row['creator_id']==prior['creator_id'] and row['facts']==prior['facts']:
                    row['evidence_source']='Restored · '+prior.get('evidence_source','Reviewed decision').removeprefix('Restored · ')
                    if 'recorded' in prior:
                        row['recorded']=prior['recorded']
        p['metrics']=metrics(p)
        p['calls']=[]
        update_cost(p,check_calls+a.events)
        # A receipt handle must be unguessable even for identical briefs.
        p['plan_hash']=p['version']
        p['version']=token_urlsafe(24)
        evidence=[{k:r[k] for k in ('creator_id','facts','evidence_source','recorded') if k in r}
                  for r in p['ledger']]
        p['trail']=trail+[dict(label=description,inputs=state,order={r[0]:r[1] for r in p['items']},evidence=evidence,
                              spend=p['spent'],expected=p['expected'],hash=p['plan_hash'],cost=p['llm_cost_usd'],decisions=[{k:r[k] for k in
                              ('creator_id','action','cited_fact_ids','reason')} for r in p['ledger']])]
        remember(versions,p['version'],p,spend)
        return p
    else:
        with mutex:
            p=versions[data['version']]
            spend=a.spend=budgets[data['version']]
        if op=='approve':return dict(**p,approved=True)
        if op=='restore':
            index=data['index']
            require(type(index)==int and 0<=index<len(p['trail'])-1)
            ref=p['trail'][index]
            state=deepcopy(ref['inputs'])
            state['replay']=ref['decisions']
            state['provenance']=ref['evidence']
            state['trail']=deepcopy(p['trail'][:index])
            state['description']=ref['label']
            state['rules']=p['rules']
            ticket=token_urlsafe(16)
            remember(pending,ticket,(state,[],spend,0))
            return dict(ticket=ticket)
        require(op=='edit')
        batch=changes(data['text'],p,pools[p['date']])
        if batch:
            batch=confirm_changes(data['text'],batch,a)
        else:
            reply=respond(data['text'],p,a)
            if reply:
                with mutex:
                    update_cost(p,a.events)
                    p.setdefault('questions',[]).append(reply)
                    return dict(**reply,calls=a.events,llm_cost_usd=p['llm_cost_usd'])
        change=dict(intent='compound',value=batch) if batch else edit(data['text'],a)
        key,val=change['intent'],change['value']
        if key.startswith('why'):
            answer=why(p,val or p['items'][0][0],a)
            with mutex:update_cost(p,a.events)
            return dict(answer=answer,calls=a.events,llm_cost_usd=p['llm_cost_usd'])
        state=dict(ds=p['date'],brief=deepcopy(p['brief']),limits=p['limits'].copy(),forced=p['forced'][:])
        state['risk']=p['risk']
        state['trail']=deepcopy(p['trail'])
        state['description']=data['text']
        for entry in batch or [change]:
            apply_change(state,entry,pools[p['date']])
    ticket=token_urlsafe(16)
    remember(pending,ticket,(state,a.events,spend,time.monotonic()-started))
    l=state['limits']
    state['rules']='outside default rules' if l['share']>35 or l['max_large']>2 or l['min_creators']<4 or l['max_posts']>3 else 'default rules'
    return dict(ticket=ticket,preview=change,topic_review=topic_review,inputs={k:v for k,v in state.items() if k!='trail'},calls=a.events)

class Handler(BaseHTTPRequestHandler):
    def send(self,body,mime,status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path!='/':return self.send_error(404)
        self.send(Path('app/index.html').read_bytes(),'text/html')
    def do_POST(self):
        try:
            require(self.path=='/api' and self.headers.get_content_type()=='application/json')
            if not same_origin(self.headers.get('Host'),self.headers.get('Origin')):
                return self.send(b'{"error":"Origin rejected"}','application/json',403)
            size=int(self.headers['Content-Length'])
            require(0<size<=8192)
            result=handle(json.loads(self.rfile.read(size)))
            self.send(json.dumps(result,allow_nan=False).encode(),'application/json')
        except (KeyError,TypeError,ValueError,AttributeError,IndexError,OverflowError) as err:
            self.send(json.dumps(dict(error=str(err) if isinstance(err,ValueError) else 'Check the change or reopen the brief')).encode(),'application/json',400)

if __name__=='__main__':
    port=int(os.environ.get('PORT','8077'))
    Path('work').mkdir(exist_ok=True)
    # Validate both artifacts before accepting any HTTP requests.
    if list(pools)!=list(snapshots()):
        raise ValueError('Snapshot dates disagree')
    runtime.warm()
    server=ThreadingHTTPServer(('0.0.0.0',port),Handler)
    print(f'Campaign studio listening on port {server.server_port}',flush=True)
    server.serve_forever()
