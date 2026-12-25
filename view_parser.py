"""Use the original JSON token so near-integer values cannot round into eligibility."""
import json
from decimal import Decimal

def decode(line):
    return json.loads(line,parse_float=Decimal,parse_constant=Decimal)

def normalize(value):
    if value is None:
        return None,'missing'
    if type(value) not in (int,float,Decimal):
        return None,'non_numeric'
    n=Decimal(value)
    if not n.is_finite():
        return None,'nonfinite'
    if n<0:
        return None,'negative'
    if n!=n.to_integral_value():
        return None,'fractional'
    if n>=2**63:
        return None,'sqlite_overflow'
    return int(n),'valid'

def whole(value):
    return normalize(value)[0]
