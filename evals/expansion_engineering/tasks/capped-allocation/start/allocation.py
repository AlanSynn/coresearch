def allocate(total, strata):
    out = {}
    weight = sum(w for w,cap in strata.values())
    for name,(w,cap) in strata.items():
        out[name] = min(cap,round(total*w/weight)) if weight else 0
    return out
