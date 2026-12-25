import json, math
from datetime import date
from pathlib import Path
cfg=json.loads(Path("config/base.yaml").read_text())

def allowed(value):
    try:
        day=date.fromisoformat(value[:10])
    except (TypeError,ValueError):
        return False
    return day.isoformat()<cfg["cutoff"]

def expected(usual,q50,residuals,cap):
    if cap<=0 or not residuals:
        raise ValueError("Provide a positive cap and calibration residuals")
    factor=math.fsum(math.exp(max(-cap,min(cap,r))) for r in residuals)/len(residuals)
    return max(0,(usual+1)*math.exp(q50)*factor-1)
