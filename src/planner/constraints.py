"""Shared validation for the historical and web planners."""
import json,re
from pathlib import Path

params=json.loads(Path("config/stage3.json").read_bytes())

def pattern(words):
    if not words or any(not x.strip() for x in words):raise ValueError('Enter keywords for both lists.')
    return re.compile(r'\b('+'|'.join(map(re.escape,words))+r')\b',re.I)

def verify(plan,people,budget):
    if len(plan)<4 or sum(people[ch][0]>=1000000 for ch in plan)>2:raise ValueError('Creator limit')
    if any(type(n)!=int or not 1<=n<=3 or n*people[ch][1]*100>35*budget for ch,n in plan.items()):raise ValueError('Post or share limit')
    cost=sum(n*people[ch][1] for ch,n in plan.items())
    if cost>budget:raise ValueError('Overspent')
    return cost
