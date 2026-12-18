from __future__ import annotations
import json, hashlib, re

def obj(value, required, optional=()):
    if not isinstance(value,dict) or not required.issubset(value) or set(value)-set(required)-set(optional):
        raise ValueError("invalid object fields")

def label(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}",value):
        raise ValueError("invalid identifier")
    return value

def labels(value):
    if not isinstance(value,list) or len(value)>10000: raise ValueError("invalid identifiers")
    result=[label(x) for x in value]
    if len(set(result))!=len(result): raise ValueError("duplicate identifier")
    return sorted(result)

def integer(value, lo, hi):
    if type(value) is not int or not lo<=value<=hi: raise ValueError("integer out of range")
    return value

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def evaluate(d):
    obj(d,{'now','scheduled_at','plan_revision','requirements','evidence','grace'})
    now=integer(d['now'],0,10**12); due=integer(d['scheduled_at'],0,10**12); grace=integer(d['grace'],0,86400); rev=label(d['plan_revision'])
    req=d['requirements']; evidence=d['evidence']
    if not isinstance(req,dict) or not req or not isinstance(evidence,dict): raise ValueError("invalid requirements")
    gaps={}
    for name,window in sorted(req.items()):
        label(name); integer(window,1,10**9); e=evidence.get(name)
        if e is None: gaps[name]='missing'; continue
        obj(e,{'checked','revision','verified'})
        stamp=integer(e['checked'],0,10**12)
        if e['revision']!=rev: gaps[name]='plan_changed'
        elif e['verified'] is not True: gaps[name]='unverified'
        elif stamp>now: gaps[name]='future'
        elif stamp<due-window or now-stamp>=window: gaps[name]='stale'
    in_window=due<=now<=due+grace
    return {'reuse':in_window and not gaps,'in_review_window':in_window,'gaps':gaps,'fallback_required':not(in_window and not gaps)}
