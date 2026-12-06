def summarize(tasks, arms, rows):
    best = {}
    for row in rows:
        if row["state"] == "completed":
            key = row["task"], row["arm"]
            best[key] = max(row["score"],best.get(key,float("-inf")))
    pairs, excluded = [], []
    for name in tasks:
        a,b = [best.get((name,arm)) for arm in arms]
        if a is not None and b is not None:
            pairs.append((name,b-a))
        else:
            excluded.append((name,"completed" if a is not None else "missing",
                             "completed" if b is not None else "missing"))
    ds = [v for _,v in pairs]
    return dict(pairs=pairs,excluded=excluded,wins=sum(x>0 for x in ds),ties=ds.count(0),
                losses=sum(x<0 for x in ds),mean_delta=sum(ds)/len(ds) if ds else 0)
