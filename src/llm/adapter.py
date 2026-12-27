"""Replay reviewed fixtures by default. No network or key lookup on a cache miss."""
import re,os,json,time,hashlib,urllib.request
from pathlib import Path
from decimal import Decimal
from threading import Lock
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor

config=json.loads(Path('config/llm.yaml').read_text())
# Interactive deadlines only. Keep the recorder, smoke and evaluation budgets separate.
INTERACTIVE_SECONDS={'brief':6.5,'edit':4.5,'compound':4.5,'question':4.5,'why':4.5}
cache_path=Path('src/llm/cache.json')
lock=Lock()
workers=ThreadPoolExecutor(max_workers=4)

@lru_cache(maxsize=2)
def fixtures(path):
    return json.loads(path.read_text())

class Spend:
    """One shared allowance per campaign lineage, with a stricter service-wide ceiling."""
    def __init__(self,limit):
        self.limit=Decimal(limit)
        self.used=Decimal(0)
        self.rulings={}
        if not self.limit.is_finite() or self.limit<0:
            raise ValueError('Invalid USD limit')

    def reserve(self,amount):
        with lock:
            if self.used+amount>self.limit or service.used+amount>service.limit:
                return False
            self.used+=amount
            service.used+=amount
            return True

    def settle(self,reserved,actual):
        # Keep the reservation when a timeout leaves the provider bill unknown.
        if actual is not None:
            with lock:
                self.used+=Decimal(actual)-reserved
                service.used+=Decimal(actual)-reserved

service=Spend(os.getenv('LLM_SESSION_USD','0.10'))

def request_key(task,payload,instruction):
    request=dict(task=task,model=config['model'],version=1,instruction=instruction,input=payload,temperature=config['temperature'])
    raw=json.dumps(request,sort_keys=True,ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest(),raw

def generate_raw(prompt,timeout,extra=None):
    url='https://generativelanguage.googleapis.com/v1beta/models/'+config['model']+':generateContent'
    body=dict(contents=[dict(parts=[dict(text=prompt)])],generationConfig=dict(temperature=config['temperature'],responseMimeType='application/json'))
    if extra:body["generationConfig"].update(extra)
    req=urllib.request.Request(url,json.dumps(body).encode(),{'Content-Type':'application/json','x-goog-api-key':os.environ['GEMINI_API_KEY']})
    # Do not forward a credential through an HTTP redirect.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args):return None
    opener=urllib.request.build_opener(NoRedirect)
    with opener.open(req,timeout=timeout) as response:
        obj=json.load(response)
    return obj

def decode(raw):
    # Accept one complete JSON fence, never extract objects from surrounding prose.
    if not isinstance(raw,str):raise ValueError('body')
    match=re.fullmatch(r'\s*```(?:json)?[ \t]*\r?\n(.*?)\r?\n```\s*',raw,re.I|re.S)
    return json.loads(match[1] if match else raw)

def options(prompt):
    from src.llm.language import BRIEF_SCHEMA,resolver_schema
    request=json.loads(prompt)
    extra={'maxOutputTokens':512}
    if request['task']=='brief':
        extra['responseSchema']=BRIEF_SCHEMA
    elif request['task']=='resolver':
        payload=request['input']
        extra['responseSchema']=resolver_schema(payload.get('facts',payload))
    elif request['task'] in ('why','question'):
        extra['responseSchema']=dict(type='OBJECT',required=['text'],properties={'text':dict(type='STRING')})
    elif request['task']=='edit':
        extra['responseSchema']=dict(type='OBJECT',required=['intent','value'],properties=dict(
            intent=dict(type='STRING',enum=['set_budget','exclude','include','change_topics','change_limit','why','why_not']),
            value=dict(type='STRING')))
    elif request['task']=='compound':
        extra['responseSchema']=dict(type='OBJECT',required=['changes'],properties=dict(changes=dict(
            type='ARRAY',items=dict(type='OBJECT',required=['intent','value'],properties=dict(
                intent=dict(type='STRING',enum=['set_budget','exclude','include','change_limit','risk']),
                value=dict(type='STRING'))))))
    return extra

def gemini(prompt,timeout):
    obj=generate_raw(prompt,timeout,options(prompt))
    return ''.join(p.get('text','') for p in obj.get('candidates',[{}])[0].get('content',{}).get('parts',[]) if not p.get('thought')),obj.get('usageMetadata',{})

def charge(usage):
    if 'promptTokenCount' not in usage or 'candidatesTokenCount' not in usage:return None
    return str(Decimal(str(config['usd_per_text_input_token']))*usage['promptTokenCount']+
               Decimal(str(config['usd_per_output_token_including_thoughts']))*(usage['candidatesTokenCount']+(usage.get('thoughtsTokenCount') or 0)))

class Adapter:
    def __init__(self,offline=False,provider=gemini,cache=None,*,recording=False,budget_seconds=4):
        self.live=not offline and os.getenv('LIVE_LLM')=='1' and bool(os.getenv('GEMINI_API_KEY','').strip())
        self.cache={} if offline else (fixtures(cache_path).copy() if cache is None else cache)
        self.spend=None
        self.provider=provider
        self.events=[]
        self.semantic={}
        self.offline=offline
        # The recorder makes sequential private calls. The web budget stays shared.
        self.recording=recording
        self.deadline=time.monotonic()+budget_seconds
    def ask(self,task,payload,instruction,validate,fallback,retries=0):
        from src.llm.language import ResolverError,REPAIRS
        collect=self.recording and task=='resolver'
        if collect:
            retries=1
        for attempt in range(retries+1):
            key,prompt=request_key(task,payload,instruction)
            start=time.monotonic()
            source='offline'; usage={}; error=None
            try:
                ceiling=INTERACTIVE_SECONDS.get(task,config['timeout_seconds']) if self.spend is not None else config['timeout_seconds']
                if task=='resolver' and self.spend is not None:
                    # Reuse only a validated response to an identical evidence prompt
                    # in this campaign. The remaining solve deadline covers all rulings.
                    ceiling=6.5
                    if not self.offline and key in self.spend.rulings:
                        self.cache[key]=self.spend.rulings[key]
                timeout=min(ceiling,self.deadline-start)
                if task=='brief' and key not in self.cache and (not self.live or self.spend is not None):
                    from src.llm.language import PREVIOUS_BRIEF, OLD_BRIEF
                    for previous in (PREVIOUS_BRIEF, OLD_BRIEF):
                        prior,_=request_key(task,payload,previous)
                        if prior in self.cache:
                            key=prior
                            break
                cached=self.spend is not None and key in self.cache
                if self.live and not cached and self.spend is not None:
                    # Reserve conservatively at one token per UTF-8 byte including schema,
                    # plus framing overhead and the bounded generation.
                    size=len(prompt.encode())+len(json.dumps(options(prompt)).encode())+512
                    reserve=Decimal(charge(dict(promptTokenCount=size,candidatesTokenCount=512)))
                    minimum=1.1 if task=='resolver' else .15
                    if timeout<minimum or not self.spend.reserve(reserve):
                        self.live=False
                        error='deadline' if timeout<minimum else 'spend_cap'
                if self.live and not cached and (collect or start<self.deadline) and os.environ.get('GEMINI_API_KEY'):
                    source='live'
                    timeout=12 if collect else min(ceiling,self.deadline-start)
                    if self.spend is None:
                        raw,usage=self.provider(prompt,timeout)
                    else:
                        future=workers.submit(self.provider,prompt,timeout)
                        try:
                            raw,usage=future.result(timeout=timeout)
                            if charge(usage) is None:raise ValueError('Missing usage')
                        finally:
                            future.cancel()
                            self.spend.settle(reserve,charge(usage))
                elif cached or (not self.live and key in self.cache):
                    source='cache'
                    entry=self.cache[key]
                    raw=entry['response'];usage=entry.get('usage',{})
                else:break
                value=validate(decode(raw))
                if self.spend is not None and task=='resolver' and source=='live':
                    with lock:
                        if len(self.spend.rulings)<64:
                            self.spend.rulings[key]=dict(response=raw,usage=usage)
                if self.spend is None and task=='resolver' and source=='live' and 'agents' in payload and self.provider is gemini:
                    self.semantic[key]=dict(prompt=prompt,response=raw,usage=usage,model=config['model'])
                return value
            except Exception as exc:
                if isinstance(exc,ResolverError):
                    error='ValueError: '+exc.code
                elif isinstance(exc,json.JSONDecodeError):
                    error='ValueError: invalid_json'
                else:
                    error=type(exc).__name__
                if self.spend is not None and source=='live' and (not isinstance(exc,ValueError) or charge(usage) is None):
                    self.live=False
                    continue
                if task=='resolver' and isinstance(exc,ValueError):
                    code='invalid_json' if isinstance(exc,json.JSONDecodeError) else getattr(exc,'code',None)
                    hint=REPAIRS.get(code,'validation_failed: Regenerate the ruling under the supplied schema.')
                    payload=dict(payload,repair=hint)
                elif not collect:
                    payload=dict(payload,repair='Correct invalid response according to schema')
            finally:
                self.log(task,key,source,usage,start,error,attempt)
        if self.spend is not None and source=='live' and key in self.cache:
            self.live=False
            return self.ask(task,payload,instruction,validate,fallback)
        if source!='offline':self.log(task,key,'offline',{},time.monotonic(),None,attempt)
        return fallback()
    def log(self,task,key,source,usage,start,error,attempt):
        event=dict(task=task,key=key,model=config['model'],mode=source,attempt=attempt,error=error,
                   input_tokens=usage.get('promptTokenCount'),output_tokens=usage.get('candidatesTokenCount'),
                   thoughts=usage.get('thoughtsTokenCount'),cached=usage.get('cachedContentTokenCount'),
                   usage=usage,elapsed_ms=round((time.monotonic()-start)*1000,4),
                   original_usd=charge(usage),incremental_usd=charge(usage) if source=='live' else '0')
        self.events.append(event)
        if key in self.semantic and source=='live' and not error:
            record=dict(self.semantic[key],receipt=event)
            with lock,Path('work/gemini_resolver.jsonl').open('a',encoding='utf8') as dst:
                dst.write(json.dumps(record)+'\n')
        with lock,Path('work/stage7_calls.jsonl').open('a') as f:f.write(json.dumps(event)+'\n')
