"""Only structural fields carry numbers. Generated prose is checked before rendering."""
import re,json,unicodedata
from pathlib import Path

catalog=json.loads(Path('config/briefs.json').read_text())['briefs']
TOKEN=re.compile(r'{{(f[0-9]+)}}')
PROFILE={'headset':['gaming','headset','gaming headset'],'snack':['snack','protein'],'sunscreen':['sunscreen','spf']}
LIMITS=dict(max_posts=3,min_creators=4,max_large=2,share=35)
OLD_BRIEF='Return JSON {brand:string,goal:string,topics:string[],avoid:string[],budget_inr:integer,excluded_creators:string[],unsupported:string[]}. Extract only explicit requirements. Age, gender, location and conversions are unsupported.'
ARRAYS=('topics','avoid','excluded_creators','unsupported')
BRIEF_SCHEMA={'type':'OBJECT','required':['budget_inr','topics'],
    'properties':{'brand':{'type':'STRING'},'goal':{'type':'STRING'},
                  'budget_inr':{'type':'INTEGER'},
                  **{k:{'type':'ARRAY','items':{'type':'STRING'}} for k in ARRAYS}}}
BRIEF=OLD_BRIEF+' Default goal to "views" when absent or for reach/awareness. Return unmentioned arrays as [], brand as an empty string. Extract nonempty topics. Convert lakh to 100000 INR. Return only JSON.'
PREVIOUS_BRIEF=BRIEF
BRIEF+=(' Keep specific product terms. Unless explicitly restricted, also include relevant parent keywords'
        ' for gaming (gaming, gameplay, esports, review, unboxing) or consumer tech (tech, technology,'
        ' review, unboxing, pc build). Never broaden unrelated categories or turn exclusions into topics.')

class BriefError(ValueError):
    def __init__(self,field):
        self.field=field
        super().__init__('Invalid brief field '+field)

EDIT='Return JSON {intent:string,value:string}. Use set_budget, exclude, include, change_topics, change_limit, why or why_not. Preserve literal values.'
WHY='Return JSON {text:string}. Explain using only supplied {{fact_id}} placeholders for every quantity and creator. No literal identifiers or numbers.'
RULE='Return JSON {creator_id:string,action:keep|cap_1|exclude,cited_fact_ids:string[],reason:string}. Use the candidate value, cite the evidence and refer to creators and quantities only via {{fact_id}} in reason. Prefer cap_1 for uncertainty.'

def require(ok):
    if not ok:raise ValueError('Unrecognized or inconsistent request')

def ground(message,facts,allowed=None):
    require(isinstance(message,str) and 0<len(message.strip())<=600)
    ids=TOKEN.findall(message)
    rest=TOKEN.sub(' ',message)
    require(ids and all(i in facts and (allowed is None or i in allowed) for i in ids))
    require(not any(c.isdigit() or unicodedata.category(c)=='Sc' or c in '{}%％' for c in rest))
    require(not any(str(facts[i]) in rest for i in facts if re.fullmatch('C[0-9]+',str(facts[i]))))
    return TOKEN.sub(lambda m:str(facts[m[1]]),message)

def money(s):
    matches=re.findall(r'(?<![\w.])(?:₹\s*|rs\.?\s*|inr\s*)?(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lac|l|k)?\b',s.lower())
    require(len(matches)==1)
    from decimal import Decimal
    raw,unit=matches[0]
    require(',' not in raw or re.fullmatch(r'\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+',raw))
    value=Decimal(raw.replace(',',''))*({'':1,'k':1000}.get(unit,100000))
    require(value==int(value) and 0<value<=10**10)
    return int(value)

def profile(text):
    matches=[p for p,keywords in PROFILE.items() if any(re.search(r'\b'+k+r'\b',text.lower()) for k in keywords)]
    require(len(matches)==1)
    return matches[0]

def parse(text,adapter):
    require(isinstance(text,str) and 0<len(text)<=1500)
    excluded=re.findall(r'\bC\d{4}\b',text.upper())
    clean=re.sub(r'\bC\d{4}\b','',text,flags=re.I)
    unsupported=[name for name,regex in dict(age=r'age|teen|years? old|\d+\s*[-–]\s*\d+',gender='gender|women|men|female|male|girls|boys',location='location|city|country|india|delhi|mumbai|region|geo|based in',conversions='conversions?|sales|purchases|roi|roas|leads').items() if re.search(r'\b(?:'+regex+r')\b',clean,re.I)]
    amounts=re.sub(r'\d+\s*[-–]\s*\d+|\d+\s*years? old','',clean)
    # Keep explicit avoidance terms in addition to the safety vocabulary.
    avoid=re.search(r'\b(?:avoid|without)\s+([^;\n]+)',clean,re.I)
    name=re.search(r'(?:brand[: ]+|^)([A-Za-z][\w-]*)',text)
    base=dict(brand=name[1] if name else '',goal='views',topics=[],avoid=[],budget_inr=money(amounts),excluded_creators=excluded,unsupported=unsupported)
    try:
        spec=catalog[profile(text)]
        base.update(topics=spec['topic'],avoid=spec['avoid'])
    except ValueError:base['unsupported'].append('Specify topic keywords')
    if avoid:
        base['avoid']=base['avoid']+[term.strip() for term in avoid[1].split(',') if term.strip()]
    def check(obj):
        if not isinstance(obj,dict) or obj.keys()-base.keys():raise BriefError('object')
        obj=dict(obj)
        obj.setdefault('brand',base['brand'])
        if not isinstance(obj['brand'],str):raise BriefError('brand')
        goal=obj.get('goal')
        if goal is None:goal=''
        if not isinstance(goal,str) or goal.strip().lower() not in ('','views','reach','awareness','launch awareness'):
            raise BriefError('goal')
        obj['goal']='views'
        for k in ARRAYS:
            values=obj.setdefault(k,[])
            if not isinstance(values,list) or not all(isinstance(v,str) and v.strip() for v in values):
                raise BriefError(k)
        if not obj['topics']:raise BriefError('topics')
        if type(obj.get('budget_inr'))!=int or obj['budget_inr']!=base['budget_inr']:raise BriefError('budget_inr')
        if obj['excluded_creators']!=excluded:raise BriefError('excluded_creators')
        obj['unsupported']=sorted(set(obj['unsupported']+unsupported))
        obj['avoid']=list(dict.fromkeys(base['avoid']+obj['avoid']))
        return obj
    return adapter.ask('brief',dict(text=text),BRIEF,check,lambda:base)

def edit(text,adapter):
    s=text.strip().lower()
    if re.fullmatch(r'c\d{4}\s+hatao',s):
        return dict(intent='exclude',value=s[:5].upper())
    if re.fullmatch(r'\d+(?:\.\d+)?\s+lakhs?\s+karo',s):
        return dict(intent='set_budget',value=money(s))
    if re.fullmatch(r'max\s+[1-3]\s+posts?',s):
        return dict(intent='change_limit',value='max_posts='+s.split()[1])
    def offline():
        found=re.search(r'\bc\d{4}\b',s)
        if re.search(r"\bwhy\b|missed the cut|wasn.t selected|^why_not",s):
            rejected=re.search(r"\bnot\b|wasn.t|didn.t|missed|rejected|why_not",s)
            return dict(intent='why_not' if rejected else 'why',value=found[0].upper() if found else '')
        if s.startswith(('exclude','include','remove','add')):
            require(found and len(re.findall(r'\bc\d{4}\b',s))==1)
            return dict(intent='exclude' if s.startswith(('exclude','remove')) else 'include',value=found[0].upper())
        if 'topic' in s:return dict(intent='change_topics',value=re.split(r'topics?\s*(?:to|:|=)?\s*',s)[-1])
        for name,terms in [('max_posts','posts'),('min_creators','minimum creators|min_creators'),('max_large','large|million'),('share','share|%')]:
            if re.search(terms,s):
                nums=re.findall(r'\d+',s)
                require(len(nums)==1)
                return dict(intent='change_limit',value=name+'='+nums[0])
        return dict(intent='set_budget',value=str(money(s)))
    def check(obj):
        require(set(obj)=={'intent','value'} and isinstance(obj['value'],str))
        require(obj['intent'] in ('why','why_not','set_budget','exclude','include','change_topics','change_limit'))
        return obj
    result=adapter.ask('edit',dict(text=text),EDIT,check,offline)
    key,v=result['intent'],result['value']
    if key=='set_budget':result['value']=money(v)
    elif key=='change_limit':
        k,num=v.split('=')
        require(k in LIMITS and num.isdecimal() and int(num)<=dict(max_posts=3,min_creators=30,max_large=30,share=100)[k] and (int(num)>0 or k=='max_large'))
        result['value']={k:int(num)}
    elif key=='change_topics':
        result['value']=[t.strip() for t in v.split(',') if t.strip()]
        require(result['value'])
    else:require((not v and key=='why') or re.fullmatch(r'C\d{4}',v))
    return result

def explain(adapter,facts,template):
    def validate(obj):
        require(set(obj)=={'text'} and set(TOKEN.findall(obj['text']))==set(facts))
        return ground(obj['text'],facts)
    return adapter.ask('why',facts,WHY,validate,lambda:ground(template,facts),1)

class ResolverError(ValueError):
    # Only internal, fixed diagnostic codes may leave the validator.
    def __init__(self,code):
        self.code=code
        super().__init__(code)


ACTIONS=('keep','cap_1','exclude')


# Never construct repair requests from provider text or exception messages.
REPAIRS={
    'invalid_fields':'invalid_fields: Return exactly the four required fields.',
    'invalid_creator_id':'invalid_creator_id: Copy facts.f1 verbatim into creator_id.',
    'invalid_action':'invalid_action: Select an action from the schema enum.',
    'invalid_reason':'invalid_reason: Write a short grounded string in reason.',
    'ungrounded_reason':'ungrounded_reason: Use only allowed placeholders for creators and quantities in reason.',
    'citation_mismatch':(
        'citation_mismatch: Read only reason. Set cited_fact_ids to exactly the distinct '
        'bare IDs from its {{fN}} placeholders. No missing or unused IDs.'),
    'invalid_fact_id':'invalid_fact_id: Use only fact keys present in facts.',
    'raw_digit_in_text':'raw_digit_in_text: Replace every quantity in reason with a supplied {{fN}} placeholder.',
    'missing_agent_citations':'missing_agent_citations: Cite Intel, Trend and Audit in both reason and cited_fact_ids.',
    'missing_required_citations':'missing_required_citations: Cite the creator and audit percentile in both fields.',
    'invalid_json':'invalid_json: Return one complete JSON object with all required fields.',
}


def resolver_schema(facts):
    fields={
        'creator_id':dict(type='STRING',enum=[facts['f1']]),
        'action':dict(type='STRING',enum=list(ACTIONS)),
        'cited_fact_ids':dict(type='ARRAY',items=dict(type='STRING',enum=sorted(facts))),
        'reason':dict(type='STRING',description='Use {{fN}} tokens for every cited value. No literal digits or percentages in prose.')
    }
    return dict(type='OBJECT',properties=fields,required=list(fields),
                propertyOrdering=['creator_id','action','reason','cited_fact_ids'])


def ruling(adapter,facts):
    def validate(obj):
        if not isinstance(obj,dict) or set(obj)!={'creator_id','action','cited_fact_ids','reason'}:
            raise ResolverError('invalid_fields')
        if obj['creator_id']!=facts['f1']:
            raise ResolverError('invalid_creator_id')
        if obj['action'] not in ACTIONS:
            raise ResolverError('invalid_action')
        cites=obj['cited_fact_ids']
        if not isinstance(cites,list) or not all(isinstance(i,str) and i in facts for i in cites):
            raise ResolverError('invalid_fact_id')
        if 'f1' not in cites or not set(cites).intersection(('f2','f3','f4')):
            raise ResolverError('missing_required_citations')
        reason=obj['reason']
        if not isinstance(reason,str):
            raise ResolverError('invalid_reason')
        tokens=set(TOKEN.findall(reason))
        if not tokens<=facts.keys():
            raise ResolverError('invalid_fact_id')
        if any(c.isdigit() for c in TOKEN.sub('',reason)):
            raise ResolverError('raw_digit_in_text')
        if tokens!=set(cites):
            raise ResolverError('citation_mismatch')
        try:
            rendered=ground(reason,facts,cites)
        except ValueError as exc:
            raise ResolverError('ungrounded_reason') from exc
        return dict(**obj,rendered=rendered)
    def safe():
        if 'f2' not in facts:
            return dict(validate(dict(creator_id=facts['f1'],action='cap_1',cited_fact_ids=['f1','f3','f4'],reason='Limit {{f1}} given relevance {{f3}} and avoidance {{f4}}.')),fallback=True)
        return dict(validate(dict(creator_id=facts['f1'],action='cap_1',cited_fact_ids=['f1','f2','f3','f4'],reason='Limit {{f1}} given distrust {{f2}}, relevance {{f3}} and avoidance {{f4}}.')),fallback=True)
    from src.llm.adapter import Adapter
    if 'f12' in facts and isinstance(adapter,Adapter) and type(adapter).ask is Adapter.ask:
        from src.llm.semantic import resolve
        return resolve(adapter,facts,validate,safe)
    return adapter.ask('resolver',facts,RULE,validate,safe)

