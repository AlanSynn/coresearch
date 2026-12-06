def reconcile(limits, events):
    reports = {p: {"spent": 0, "held": 0, "available": v} for p, v in limits.items()}
    holds = {}
    rejected = []
    for event in events:
        r = reports[event["project"]]
        job, op, amount = event["job"], event["op"], event.get("amount", 0)
        if op == "reserve":
            if amount > r["available"]:
                rejected.append(event["eid"])
                continue
            holds[job] = amount
            r["held"] += amount
            r["available"] -= amount
        elif job in holds:
            freed = holds.pop(job)
            r["held"] -= freed
            r["available"] += freed
            if op == "settle":
                r["spent"] += min(amount, freed)
                r["available"] -= min(amount, freed)
        else:
            rejected.append(event["eid"])
    return reports, rejected
