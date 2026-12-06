def _amount(x):
    if type(x) is not int or x < 0:
        raise ValueError("nonnegative integer amount required")
    return x


def reconcile(limits, events):
    reports = {p: {"spent": 0, "held": 0, "available": _amount(v)} for p, v in limits.items()}
    jobs, seen, rejected = {}, {}, []
    for e in events:
        eid, p, op = e["eid"], e["project"], e["op"]
        if eid in seen:
            if seen[eid] != e:
                raise ValueError("conflicting delivery")
            continue
        if p not in reports or op not in {"reserve", "settle", "cancel"}:
            raise ValueError("unknown operation or project")
        amount = _amount(e["amount"]) if op != "cancel" else 0
        seen[eid] = dict(e)
        job, r = (p, e["job"]), reports[p]
        if op == "reserve":
            if job in jobs or amount > r["available"]:
                rejected.append(eid)
                continue
            jobs[job] = amount
            r["held"] += amount
        elif jobs.get(job) is None:
            rejected.append(eid)
            continue
        else:
            r["held"] -= jobs[job]
            jobs[job] = None
            if op == "settle":
                r["spent"] += amount
        r["available"] = limits[p] - r["spent"] - r["held"]
    return reports, rejected
