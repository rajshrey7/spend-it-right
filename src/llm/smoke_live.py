"""Single synthetic brief, no adapter replay, retries or raw error messages."""
from src.llm.adapter import config,gemini,charge,request_key,decode
from src.llm.language import BRIEF,parse,require,BriefError
import os,time,json,sys,urllib.error

def smoke(send=gemini):
    if os.environ.get('LIVE_LLM')!='1' or not os.environ.get('GEMINI_API_KEY'):
        print('Requires LIVE_LLM=1 and GEMINI_API_KEY in the process environment.')
        return 2
    start=time.perf_counter()
    result=dict(model=config['model'],http_status=None,input_tokens=None,output_tokens=None,thoughts=None,cost_usd=None,validated=False)
    if not __debug__:raise ValueError('Optimization disabled for validation')
    class Once:
        def ask(self,task,payload,instruction,validate,fallback,retries=0):
            require(task=='brief' and instruction==BRIEF)
            _,prompt=request_key(task,payload,instruction)
            body,meter=send(prompt,config['timeout_seconds'])
            result.update(http_status=200,input_tokens=meter.get('promptTokenCount'),output_tokens=meter.get('candidatesTokenCount'),thoughts=meter.get('thoughtsTokenCount'),cost_usd=charge(meter))
            return validate(decode(body))
    try:
        data=parse('Acme gaming headset 6 lakh',Once())
        result['validated']=data['budget_inr']==600000
    except urllib.error.HTTPError as err:
        result.update(http_status=err.code,failure='http')
    except BriefError as err:
        result.update(failure='schema',field=err.field)
    except json.JSONDecodeError:
        result.update(failure='json',field='body')
    except Exception:
        result['failure']='transport_or_response'
    result['ms']=round((time.perf_counter()-start)*1000,2)
    print(json.dumps(result))
    return 0 if result['validated'] and result['cost_usd'] is not None else 1
if __name__=='__main__':sys.exit(smoke())
