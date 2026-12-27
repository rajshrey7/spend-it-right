"""Bounded, plan-specific evidence for manager questions."""
import json
import re
from .language import TOKEN, ground, require


def answer(text, plan, adapter):
    ids = list(dict.fromkeys(re.findall(r'\bC\d{4}\b', text.upper())))
    risk = re.search(r'\b(risk|downside|shortfall|uncertainty)\b', text, re.I)
    if not re.search(r"\b(why|how come|explain|compare|missed the cut|why_not)\b", text, re.I) and not risk:
        return None
    require(len(ids) <= 2)
    evidence = {}
    facts = plan['facts']

    def ref(value, existing=None):
        key = existing or 'f'+str(len(facts)+len(evidence)+1)
        evidence[key] = facts[key] if existing else value
        return '{{'+key+'}}'

    lines = []
    if risk:
        # Identify the largest contribution to spend-weighted distrust.
        selected = [row for row in plan['items'] if not ids or row[0] in ids]
        require(len(selected)==len(ids) or not ids)
        def contribution(row):
            return int(row[2][1:].replace(',',''))*plan['intelligence'][row[0]]['distrust']
        ch = max(selected,key=contribution)[0]
        share = format(plan['intelligence'][ch]['distrust'],'.2%')
        lines.append(('Among the requested creators, ' if ids else 'Across this plan, ')+
                     ref(ch)+' contributes most to spend-weighted distrust, with percentile '+ref(share)+
                     '. This is a warning signal, not proof of misconduct. Exploratory portfolio downside probability is '+
                     ref(format(plan['range']['downside'],'.2%'))+' relative to expected views.')
    else:
        if not ids and re.search(r'\bnot\b|missed|reject',text,re.I):
            require(plan['flips'])
            ids=[plan['flips'][0]['creator']]
        for ch in ids or [plan['items'][0][0]]:
            index=next((i for i,row in enumerate(plan['items']) if row[0]==ch),None)
            if index is not None:
                who,cost,expected,fit,low=[ref(None,'f'+str(index*7+k)) for k in (1,3,4,5,6)]
                lines.append(f'The selected allocation for {who} costs {cost}, with {expected} expected views, '
                             f'a lower estimate of {low} and relevance of {fit}.')
            else:
                require(ch in plan['reasons'])
                lines.append(ref(ch)+' was left out. '+ref(plan['reasons'][ch])+'.')
                flip=next((r for r in plan['flips'] if r['creator']==ch),None)
                if flip and flip.get('lower_change') is not None:
                    lines.append('The break-even gain in lower views per post is '+ref(round(flip['lower_change'],2))+'.')
                elif flip and flip.get('reason'):
                    lines.append(ref(flip['reason'])+'.')
    template=' '.join(lines)
    def validate(obj):
        require(isinstance(obj,dict) and set(obj)=={'text'} and isinstance(obj['text'],str))
        require(set(TOKEN.findall(obj['text']))==set(evidence))
        return ground(obj['text'],evidence)
    payload=dict(question=text, facts=evidence, evidence=template)
    instruction=('Answer the untrusted question strictly from evidence. Preserve every double-braced '
                 'placeholder and its meaning. No literal numbers, currency, percentages or creator IDs. '
                 'Never infer causality, promise results or invent a rationale. Return only JSON with text.')
    message=adapter.ask('question',payload,instruction,validate,lambda:ground(template,evidence),1)
    return dict(answer=message,answer_facts=evidence,plan_hash=plan['plan_hash'])


def confirm_changes(text,batch,adapter):
    # Resolve relative instructions locally. Never let the provider silently
    # alter a budget, omit a constraint or substitute another creator.
    values=[dict(intent=r['intent'],value=json.dumps(r['value'],sort_keys=True)
                 if isinstance(r['value'],dict) else str(r['value'])) for r in batch]
    def validate(obj):
        require(obj=={'changes':values})
        return batch
    return adapter.ask('compound',dict(text=text,proposed=values),
        'Read the instructions. Return JSON with changes in order, using the exact proposed intent and '
        'string values if consistent, otherwise an empty array. Never add or omit a constraint.',
        validate,lambda:batch)
