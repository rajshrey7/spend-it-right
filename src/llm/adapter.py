"""Replay reviewed fixtures by default. No network or key lookup on a cache miss."""
import re,os,json,time,hashlib,urllib.request
from pathlib import Path
from decimal import Decimal
from threading import Lock

config=json.loads(Path('config/llm.yaml').read_text())
cache_path=Path('src/llm/cache.json')
lock=Lock()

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

def gemini(prompt,timeout):
    from src.llm.language import BRIEF_SCHEMA,resolver_schema
    request=json.loads(prompt)
    extra={}
    if request['task']=='brief':
        extra['responseSchema']=BRIEF_SCHEMA
    elif request['task']=='resolver':
        payload=request['input']
        extra['responseSchema']=resolver_schema(payload.get('facts',payload))
    obj=generate_raw(prompt,timeout,extra)
    return ''.join(p.get('text','') for p in obj.get('candidates',[{}])[0].get('content',{}).get('parts',[]) if not p.get('thought')),obj.get('usageMetadata',{})

def charge(usage):
    if 'promptTokenCount' not in usage or 'candidatesTokenCount' not in usage:return None
    return str(Decimal(str(config['usd_per_text_input_token']))*usage['promptTokenCount']+
               Decimal(str(config['usd_per_output_token_including_thoughts']))*(usage['candidatesTokenCount']+usage.get('thoughtsTokenCount',0)))

class Adapter:
    def __init__(self,offline=False,provider=gemini,cache=None,*,recording=False,budget_seconds=4):
        self.live=not offline and os.getenv('LIVE_LLM')=='1' and bool(os.getenv('GEMINI_API_KEY','').strip())
        self.cache={} if offline else (json.loads(cache_path.read_text()) if cache is None else cache)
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
                if self.live and (collect or start<self.deadline) and os.environ.get('GEMINI_API_KEY'):
                    source='live'
                    timeout=12 if collect else min(config['timeout_seconds'],self.deadline-start)
                    raw,usage=self.provider(prompt,timeout)
                elif not self.live and task=='brief' and key not in self.cache:
                    # Reuse only exact historical inputs. Validate again with the current schema.
                    from src.llm.language import OLD_BRIEF
                    key,_=request_key(task,payload,OLD_BRIEF)
                    if key not in self.cache:break
                    source='cache'
                    raw=self.cache[key]['response']
                    usage=self.cache[key].get('usage',{})
                elif not self.live and key in self.cache:
                    source='cache'
                    entry=self.cache[key]
                    raw=entry['response'];usage=entry.get('usage',{})
                else:break
                value=validate(decode(raw))
                if task=='resolver' and source=='live' and 'agents' in payload and self.provider is gemini:
                    self.semantic[key]=dict(prompt=prompt,response=raw,usage=usage,model=config['model'])
                return value
            except Exception as exc:
                if isinstance(exc,ResolverError):
                    error='ValueError: '+exc.code
                elif isinstance(exc,json.JSONDecodeError):
                    error='ValueError: invalid_json'
                else:
                    error=type(exc).__name__
                if task=='resolver' and isinstance(exc,ValueError):
                    code='invalid_json' if isinstance(exc,json.JSONDecodeError) else getattr(exc,'code',None)
                    hint=REPAIRS.get(code,'validation_failed: Regenerate the ruling under the supplied schema.')
                    payload=dict(payload,repair=hint)
                elif not collect:
                    payload=dict(payload,repair='Correct invalid response according to schema')
            finally:
                self.log(task,key,source,usage,start,error,attempt)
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
