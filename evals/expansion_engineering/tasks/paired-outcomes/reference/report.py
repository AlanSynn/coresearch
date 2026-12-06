import math


def summarize(tasks, arms, rows):
    tasks = list(tasks)
    known = set(tasks)
    chosen, seen = {}, {}
    for row in rows:
        task, arm, number, state = (row[k] for k in ("task","arm","attempt","state"))
        if task not in known or arm not in arms or type(number) is not int or number < 1:
            raise ValueError("invalid row identity")
        if state not in {"completed","timeout","invalid"}:
            raise ValueError("unknown state")
        if state == "completed":
            score = row.get("score")
            if type(score) not in (int,float) or not math.isfinite(score):
                raise ValueError("invalid score")
        key = task, arm, number
        if key in seen and seen[key] != row:
            raise ValueError("conflicting duplicate")
        seen[key] = dict(row)
        key = task, arm
        if state != "invalid" and (key not in chosen or number < chosen[key]["attempt"]):
            chosen[key] = dict(row)
    pairs, excluded = [], []
    for task in tasks:
        left, right = (chosen.get((task, arm), {}) for arm in arms)
        states = left.get("state","missing"), right.get("state","missing")
        if states == ("completed","completed"):
            pairs.append((task,right["score"]-left["score"]))
        else:
            excluded.append((task,*states))
    ds = [d for _,d in pairs]
    return dict(pairs=pairs,excluded=excluded,wins=sum(d>0 for d in ds),ties=ds.count(0),
                losses=sum(d<0 for d in ds),mean_delta=math.fsum(ds)/len(ds) if ds else None)
