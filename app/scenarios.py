"""Parse supported compound instructions atomically before any allocation."""
import re
from src.llm.language import money,require

def changes(text,p,pool):
    parts=re.split(r'\s*(?:,(?!\d)|;|\band\b)\s*',text.lower().strip().rstrip('.'))
    if not text.lower().strip().startswith(('limit','exclude','remove','include','add','budget','reduce','set','change','cut','max','risk','cap','drop')):
        return []
    if len(parts)==1 and not re.search(r'riskiest|top[ -]risk|risk penalty|limit everyone',text.lower()):
        return []
    result=[]
    seen=set()
    for part in filter(None,parts):
        if re.fullmatch(r'(?:exclude|drop|remove) (?:the )?(?:riskiest|top[ -]risk|highest[ -]risk) creator',part):
            creator=max(sorted(r[0] for r in p['items']),key=lambda k:pool[k]['distrust'])
            intent,value='exclude',creator
        elif re.fullmatch(r'(?:exclude|include|remove|add) c\d{4}',part):
            verb,creator=part.split()
            intent,value=('exclude' if verb in ('exclude','remove') else 'include'),creator.upper()
        elif re.fullmatch(r'(?:limit everyone to|max posts|cap posts at|limit posts to) [123](?: posts?)?',part):
            intent,value='change_limit',dict(max_posts=int(re.search(r'\d',part)[0]))
        elif re.fullmatch(r'risk penalty (10|25|50)%',part):
            intent,value='risk',int(part.split()[-1][:-1])/100
        elif re.fullmatch(r'(?:(?:reduce|cut|set|change) (?:the )?)?budget(?: to)? [₹\d., ]+(?:lakhs?|l|k)?',part):
            intent,value='set_budget',money(part)
        else:
            raise ValueError('Please specify a budget, creator, post cap or risk penalty for each change.')
        field=value if intent in ('exclude','include') else intent
        require(field not in seen)
        seen.add(field)
        result.append(dict(intent=intent,value=value))
    require(result)
    return result

def apply_change(state,change,pool):
    key,val=change['intent'],change['value']
    b=state['brief']
    if key=='set_budget':b['budget_inr']=val
    elif key=='change_topics':b['topics']=val
    elif key=='change_limit':state['limits'].update(val)
    elif key=='risk':state['risk']=val
    else:
        require(key in ('include','exclude') and val in pool)
        exclusions=set(b['excluded_creators'])
        forced=set(state['forced'])
        if key=='include':
            exclusions.discard(val)
            forced.add(val)
        else:
            forced.discard(val)
            exclusions.add(val)
        state['forced']=sorted(forced)
        b['excluded_creators']=sorted(exclusions)

def metrics(p):
    return dict(cpm=p['spent']*1000/p['expected'] if p['expected']>0 else None,
                risk_share=p['exposure'],largest_share=p['concentration'])

class Replay:
    def __init__(self,decisions):
        self.decisions={r['creator_id']:r for r in decisions}
        self.events=[]

    def ask(self,task,payload,instruction,validate,fallback,retries=0):
        require(task=='resolver')
        ruling=self.decisions[payload['f1']]
        return dict(validate(ruling),evidence_source='Restored decision')
