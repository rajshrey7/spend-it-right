"""Live evidence and validated replay. Reviewed legacy fixtures stay separate."""
import json
from pathlib import Path
from .adapter import request_key,config
from .language import RULE,ResolverError,REPAIRS

FIELDS={
    'creator':'f1','audit_distrust_percentile':'f2','topic_fit':'f3',
    'avoidance_share':'f4','planner_value_per_rupee':'f5','trend_log_growth':'f6',
    'trend_rank_eligible':'f7','intel_first_slot_expected_views':'f8',
    'intel_first_slot_low':'f9','intel_first_slot_high':'f10',
    'intel_view_interval_width':'f11','audit_strongest_relative_signal':'f12'
}
PROMPT=RULE+"""
The schema keys are creator_id, action, cited_fact_ids and reason.
Copy facts.f1 verbatim into creator_id. Write reason FIRST, then derive
cited_fact_ids from reason alone. Only reason counts as explanation text.
Do not count creator_id, action, the agents map, the input facts or examples.
Use double braces around each value reference in reason, including {{f1}}
for the candidate. Cite a distrust percentile, trend and Intel evidence.
Every placeholder used in reason must have its bare ID in cited_fact_ids.
Every listed ID must appear in reason. No extra IDs, no missing IDs.
List each ID once even if its placeholder occurs more than once.
Never write literal digits, percentages, currency, actions containing digits
or creator IDs in reason. Return one JSON object.
Paired example for the reason and its complete citation list:
"reason": "Limit {{f1}} because distrust {{f2}} outweighs growth {{f6}} and expected views {{f8}}.",
"cited_fact_ids": ["f1", "f2", "f6", "f8"]
If adding a signal such as {{f12}} to the reason, also add its bare ID to
the list. Omit all unused facts from the list.

Use agents as a field-to-fact map. Read values only from facts. Higher log growth,
lower rank and higher expected views favor buying. Weigh downside and interval
width against distrust and avoidance. A strongest signal describes relative rank,
not proof of misconduct. Explain the tradeoff. Cite Intel, Trend and Audit facts
when available. Check exact equality of both sets before returning.
"""

from functools import lru_cache

@lru_cache(maxsize=2)
def reviewed(path):
    return tuple(path.read_bytes().splitlines())

def resolve(adapter,facts,validate,safe):
    payload=dict(agents={k:v for k,v in FIELDS.items() if v in facts},facts=facts)
    key,prompt=request_key('resolver',payload,PROMPT)
    # A repaired prompt has its own receipt key. Match the exact authorized
    # variant and revalidate the reply against this candidate before use.
    variants={prompt:key}
    for hint in REPAIRS.values():
        repair_key,repair_prompt=request_key('resolver',dict(payload,repair=hint),PROMPT)
        variants[repair_prompt]=repair_key
    replayed=False
    if (not adapter.live or getattr(adapter,'spend',None)) and not getattr(adapter,'offline',False):
        # Prefer the reviewed, reproducible set over a local append-only archive.
        for path in (Path('src/llm/reviewed_gemini.jsonl'),Path('work/gemini_resolver.jsonl')):
            if not path.exists():
                continue
            if getattr(adapter,'spend',None) and path.name!='reviewed_gemini.jsonl':
                continue
            lines=reviewed(path) if path.name=='reviewed_gemini.jsonl' else path.read_bytes().splitlines()
            for line in reversed(lines):
                try:
                    row=json.loads(line)
                    if row['prompt'] in variants and row['model']==config['model'] and row['receipt']['mode']=='live':
                        if row['receipt']['key']!=variants[row['prompt']] or row['receipt']['error']:
                            continue
                        adapter.cache[key]=dict(response=row['response'],usage=row['usage'])
                        replayed=True
                        break
                except (ValueError,KeyError,TypeError):
                    continue
            if replayed:
                break
        if not adapter.live and key not in adapter.cache and 'f12' in facts:
            legacy={k:v for k,v in facts.items() if k in ('f1','f2','f3','f4','f5','f6')}
            fixture,_=request_key('resolver',legacy,RULE)
            if fixture in adapter.cache:
                decision=adapter.ask('resolver',legacy,RULE,validate,safe)
                return dict(decision,evidence_source='Reviewed legacy fixture' if not decision.get('fallback') else 'Fallback')
    def checked(obj):
        result=validate(obj)
        cites=set(result['cited_fact_ids'])
        if not cites.intersection(('f8','f9','f10','f11')) or not cites.intersection(('f6','f7')) or not cites.intersection(('f2','f12')):
            raise ResolverError('missing_agent_citations')
        return result
    live=adapter.live
    decision=adapter.ask('resolver',payload,PROMPT,checked,safe)
    if live and not adapter.live and decision.get('fallback'):
        return resolve(adapter,facts,validate,safe)
    if decision.get('fallback'):
        return dict(decision,evidence_source='Safe fallback')
    if not replayed and getattr(adapter,'spend',None) and adapter.events[-1]['mode']=='cache' and key in adapter.spend.rulings:
        return dict(decision,evidence_source='Campaign replay · '+config['model'])
    return dict(decision,evidence_source='Gemini receipt replay · '+config['model'] if replayed else 'Semantic resolver')
