"""Explicit development-only collection for a reviewed gaming brief."""
import json
import os
from pathlib import Path
from app.app import handle


def main():
    if os.getenv('FINAL')=='1' or os.getenv('LIVE_LLM')!='1' or not os.getenv('GEMINI_API_KEY','').strip():
        raise SystemExit('Use LIVE_LLM=1 and an environment credential on the development host.')
    if not Path('work/agent_signals.json').is_file():
        raise SystemExit('Generate the development evidence with python -m eval.visibility first.')
    preview=handle(dict(op='brief',date='2019-06-10',text='Acme gaming headset 6 lakh'),offline=True)
    result=handle(dict(op='solve',ticket=preview['ticket']),recording=True)
    events=[e for e in result['calls'] if e['task']=='resolver']
    accepted=[e for e in events if e['mode']=='live' and not e['error']]
    for event in events:
        print(json.dumps({k:event[k] for k in ('model','mode','attempt','key','input_tokens','output_tokens',
                                               'elapsed_ms','incremental_usd','error')}))
    print('Validated provider decisions',len(accepted),'of',len(result['ledger']))
    if len(accepted)!=len(result['ledger']) or not accepted:
        raise SystemExit('Incomplete live ledger. Only validated live responses are eligible for replay.')


if __name__=='__main__':
    main()
