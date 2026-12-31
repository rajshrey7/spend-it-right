"""Single-process campaign review service using verified development snapshots."""
import os
from urllib.parse import urlsplit
from src.planner.plan import *
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from secrets import token_urlsafe
from threading import Lock
from copy import deepcopy
from functools import lru_cache

from decimal import Decimal
from src.llm.adapter import Spend, INTERACTIVE_SECONDS
from src.llm.conversation import answer as respond, confirm_changes
from app import runtime
from src.planner.active import activate, NAME
budgets={}
from app.scenarios import changes,apply_change,metrics

def update_cost(p,events):
    p['calls'].extend(events)
    amounts=[e['incremental_usd'] for e in p['calls']]
    p['llm_cost_usd']=None if None in amounts else str(sum(map(Decimal,amounts),Decimal(0)))
    p['api_cost_usd']=p['llm_cost_usd']

versions={}
pending={}
mutex=Lock()
reviewed_pools={}
CURVE_BUDGETS=tuple(range(200_000,1_200_001,200_000))
PENALTIES={'conservative':.25,'balanced':.10,'aggressive':0.}


class ReviewedRuntime:
    """Capture the final solver input without repeating screening or agent calls."""
    shares=staticmethod(runtime.shares)
    signals=staticmethod(runtime.signals)
    solve_cached=staticmethod(runtime.solve_cached)

    def flips_cached(self,pool,*args):
        # This hook receives the post-review pool, including one-post caps.
        # Keep only IDs and slot counts. Forecasts stay in the immutable snapshot.
        self.slots=tuple((ch,len(r['scores'])) for ch,r in pool.items())
        return runtime.flips_cached(pool,*args)


@lru_cache(maxsize=96)
def _allocation(ds,slots,limits,forced,budget,penalty):
    # The allocation solver takes cumulative slot scores. Both inputs already include
    # publish probabilities. At zero the score is simply expected views.
    source=pools[ds]
    options={}
    for ch,n in slots:
        r=source[ch]
        scores=r['scores'][:n] if penalty==.10 else [
            e-penalty*(e-low) for e,low in zip(r['expected'][:n],r['low'][:n])]
        options[ch]=dict(person=r['person'],scores=scores)
    try:
        order=solve(options,budget,dict(limits),forced)
    except ValueError as exc:
        # No valid DP state is possible at some budgets, e.g. a forced
        # creator costs more than 35%. Do not hide verification failures.
        if str(exc)!='Unrecognized or inconsistent request':
            raise
        return None
    return tuple(order.items()),sum(options[ch]['scores'][n-1] for ch,n in order.items())


def scenario_point(p,slots,budget,penalty):
    answer=_allocation(p['date'],slots,tuple(sorted(p['limits'].items())),
                       tuple(p['forced']),budget,penalty)
    if answer is None:
        return dict(budget=budget,expected=None,spent=None,allocation=None,
                    reason='No feasible plan under the current limits and required creators.')
    order,objective=answer
    source=pools[p['date']]
    allocation=[dict(creator=ch,posts=n,spend=source[ch]['person'][1]*n,
                     expected=source[ch]['expected'][n-1]) for ch,n in order]
    return dict(budget=budget,expected=sum(r['expected'] for r in allocation),
                objective=objective,
                spent=sum(r['spend'] for r in allocation),allocation=allocation)


def recovery(data):
    """Reallocate a fully refundable cancellation under the reviewed plan rules."""
    version = data['version']
    creator = data['creator']
    with mutex:
        plan_snapshot = versions[version]
        slots = reviewed_pools[version]
    original = {row[0]: row[1] for row in plan_snapshot['items']}
    if creator not in original:
        raise ValueError('Choose a booked creator.')
    if creator in plan_snapshot['forced']:
        raise ValueError('Remove the required-creator rule before simulating this cancellation.')
    remaining = tuple(pair for pair in slots if pair[0] != creator)
    budget = plan_snapshot['brief']['budget_inr']
    point = scenario_point(plan_snapshot, remaining, budget, plan_snapshot['risk'])
    if point['allocation'] is None:
        return dict(version=version, creator=creator, feasible=False, reason=point['reason'])
    revised = {row['creator']: row['posts'] for row in point['allocation']}
    source = pools[plan_snapshot['date']]
    lost = source[creator]['expected'][original[creator]-1]
    retained = plan_snapshot['expected'] - lost
    changes = []
    for key in sorted(original.keys() | revised.keys()):
        before, after = original.get(key,0), revised.get(key,0)
        if before != after:
            changes.append(dict(creator=key, before=before, after=after,
                                change=(after-before)*source[key]['person'][1]))
    distribution = simulate(revised, snapshots()[plan_snapshot['date']], target=point['expected'])
    return dict(version=version, creator=creator, feasible=True, changes=changes,
                lost=lost, retained=retained, recovered=point['expected']-retained,
                p10=distribution['p10'], point=point)


def explore(data):
    mode=data.get('mode','balanced')
    if not isinstance(mode,str) or mode not in PENALTIES:
        raise ValueError('Choose Conservative, Balanced or Aggressive.')
    with mutex:
        version=data['version']
        p=versions[version]
        slots=reviewed_pools[version]
    penalty=PENALTIES[mode]
    result=dict(mode=mode,penalty=penalty,version=version,eligible=len(slots))
    if data['op']=='risk':
        return dict(result,point=scenario_point(p,slots,p['brief']['budget_inr'],penalty))
    points=[]
    for budget in CURVE_BUDGETS:
        point=scenario_point(p,slots,budget,penalty)
        point['marginal']=None
        if points and points[-1]['expected'] is not None and point['expected'] is not None:
            prev=points[-1]
            # Difference per lakh of budget, not spend. Never bridge an infeasible step.
            point['marginal']=(point['expected']-prev['expected'])*100_000/(budget-prev['budget'])
        points.append(point)
    return dict(result,points=points)


def workspace(p):
    """Project only selected development evidence and existing solver alternatives."""
    ds = p['date']
    pool, details = pools[ds], snapshots()[ds]['details']
    signals = runtime.signals().get(ds,{})
    keywords = [(word, pattern([word])) for word in p['brief']['topics']]
    p['intelligence'] = {}
    if 'audit_probability' in next(iter(pool.values())):
        p['stack']=NAME
    for ch, *_ in p['items']:
        row, history = pool[ch], details[ch]
        # Slot totals include publication probability. The conditional median
        # comes directly from the reference log-scale location, never the mean.
        first = history['prob'][0]
        p['intelligence'][ch] = dict(
            audit_probability=row.get('audit_probability'), probability=history['prob'], usual=history['usual'],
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


def remember(store,key,value,spend=None,slots=None):
    # Limit the lifetime of abandoned previews and old receipts on a shared host.
    with mutex:
        if len(store)>=256:
            old=next(iter(store))
            store.pop(old)
            if store is versions:
                budgets.pop(old,None)
                reviewed_pools.pop(old,None)
        if store is versions:
            budgets[key]=spend
            reviewed_pools[key]=slots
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
    if op=='manifest':
        manifest=json.loads(Path('config/artifacts_sha256.json').read_bytes())
        # Keep archived provider receipts separate from this plan's actual calls.
        manifest['receipts']=[]
        for line in Path('src/llm/reviewed_gemini.jsonl').read_bytes().splitlines():
            row=json.loads(line)
            decision=json.loads(row['response'])
            receipt=row['receipt']
            manifest['receipts'].append(dict(creator=decision['creator_id'],
                action=decision['action'],ms=receipt['elapsed_ms'],
                cost=receipt['original_usd'],tokens=row['usage']['totalTokenCount']))
        return manifest
    if op in ('resilience','replay28','stress'):
        from app.resilience import comparison,replay
        with mutex:
            key=data['version']
            saved=versions[key]
            slots=reviewed_pools[key]
            approved=saved.get('approval_recorded',False)
        if op=='stress':
            from app.resilience import stress
            return stress(saved,data['creator'],data['kind'])
        if op=='replay28':
            require(approved)
            from app.resilience import timeline
            return dict(replay(saved), series=timeline(saved))
        guard=data.get('guard',False)
        require(type(guard)==bool)
        return comparison(saved,slots,guard)
    if op=='recovery':
        return recovery(data)
    if op in ('sensitivity','risk'):
        return explore(data)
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
        reviewed=ReviewedRuntime()
        p=plan(**state,adapter=a,runtime=reviewed)
        workspace(p)
        from app.resilience import dossier
        dossier(p)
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
        p['agent_settlements']=[]
        for row in p['ledger']:
            facts=row['facts']
            concerns=[]
            if float(facts.get('f2','0%').rstrip('%'))>=90:
                concerns.append('Auditor')
            if float(facts['f3'].rstrip('%'))<=45 or float(facts['f4'].rstrip('%'))>=7:
                concerns.append('Brief fit')
            p['agent_settlements'].append(dict(creator=row['creator_id'],priority=row['trigger'],
                concerns=concerns,action=row['action'],reason=row['rendered'],
                evidence={k:facts[k] for k in row['cited_fact_ids']},moved=row['reallocated']))
        from app.resilience import comparison
        p['resilience']=comparison(p,reviewed.slots)
        p['ablation_views_without_minus_with']=p['resilience']['ablation']
        p['api_cost_usd']=p['llm_cost_usd']
        p['latency_ms']=round((time.monotonic()-started+preview_seconds)*1000,3)
        remember(versions,p['version'],p,spend,reviewed.slots)
        return p
    else:
        with mutex:
            p=versions[data['version']]
            spend=a.spend=budgets[data['version']]
        if op=='approve':
            with mutex:
                p['approval_recorded']=True
                return dict(**p,approved=True)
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
        require(op in ('edit','guard'))
        if op=='guard':
            require(type(data.get('enabled')) is bool)
            share=22 if data['enabled'] else LIMITS['share']
            batch=[dict(intent='change_limit',value=dict(share=share))]
            data=dict(data,text=f'Creator cap {share}%')
        else:
            batch=changes(data['text'],p,pools[p['date']])
        if op=='edit' and batch:
            batch=confirm_changes(data['text'],batch,a)
        elif op=='edit':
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
        if self.path in ('/healthz','/health'):
            return self.send(b'{"status":"ok"}','application/json')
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

# Explicitly collect with pytest tests app/app.py. Keep the two-file demo
# self-contained without importing a test framework at server startup.
def test_risk_choices(monkeypatch):
    import pytest
    def option(e,low):
        return dict(person=(1000,200000),expected=[e],low=[low],scores=[e-.1*(e-low)])
    pool={'A':option(100,0),'B':option(95,75),'C':option(91,91)}
    monkeypatch.setitem(globals(),'pools',{'fixture':pool})
    plan_data=dict(date='fixture',brief=dict(budget_inr=200000),forced=[],
                   limits=dict(LIMITS,min_creators=1,max_posts=1,share=100))
    monkeypatch.setitem(versions,'demo',plan_data)
    monkeypatch.setitem(reviewed_pools,'demo',tuple((ch,1) for ch in pool))
    for mode,ch,weight in [('aggressive','A',0),('balanced','B',.10),('conservative','C',.25)]:
        res=handle(dict(op='risk',mode=mode,version='demo'))
        assert res['penalty']==weight and res['point']['allocation'][0]['creator']==ch
    with pytest.raises(ValueError):
        handle(dict(op='risk',mode='custom',version='demo'))
    with pytest.raises(KeyError):
        handle(dict(op='sensitivity',version='expired'))
    plan_data['forced']=['C']
    rows=handle(dict(op='sensitivity',version='demo'))['points']
    # With C forced, the balanced second choice is B (93 vs A's 90).
    assert rows[0]['expected']==91 and rows[1]['marginal']==95/2
    assert rows[1]['objective']==91+93
    plan_data['limits']['share']=35
    rows=handle(dict(op='sensitivity',version='demo'))['points']
    assert rows[0]['expected'] is None and rows[2]['marginal'] is None
    _allocation.cache_clear()


def test_curve_matches_reviewed_plan(monkeypatch):
    monkeypatch.setenv('LIVE_LLM','0')
    preview=handle(dict(op='brief',text='Acme gaming headset 6 lakh',date='2019-06-10'))
    p=handle(dict(op='solve',ticket=preview['ticket']))
    original=deepcopy(p)
    req=dict(op='sensitivity',version=p['version'])
    points=handle(req)['points']
    assert [r['budget'] for r in points]==[200000,400000,600000,800000,1000000,1200000]
    assert points[2]['expected']==p['expected'] and points[2]['spent']==p['spent']
    assert {r['creator']:r['posts'] for r in points[2]['allocation']}=={ch:n for ch,n,*_ in p['items']}
    for a,b in zip(points,points[1:]):
        assert b['marginal']==(b['expected']-a['expected'])*100000/200000
    hits=_allocation.cache_info().hits
    assert handle(req)['points']==points and _allocation.cache_info().hits>=hits+6
    for mode in PENALTIES:
        for point in handle(dict(req,mode=mode))['points']:
            assert point['spent']<=point['budget']
            for row in point['allocation']:
                assert row['posts']<=dict(reviewed_pools[p['version']])[row['creator']]
    assert p==original


if __name__=='__main__':
    port=int(os.environ.get('PORT','8077'))
    Path('work').mkdir(exist_ok=True)
    # Validate both artifacts before accepting any HTTP requests.
    if list(pools)!=list(snapshots()):
        raise ValueError('Snapshot dates disagree')
    if Path('config/artifacts_sha256.json').exists():
        from src.planner.portable import validate
        validate()
    activate()
    runtime.warm()
    server=ThreadingHTTPServer(('0.0.0.0',port),Handler)
    print(f'Campaign studio listening on port {server.server_port}',flush=True)
    server.serve_forever()
