def _valid(x):
    return type(x) is int and x >= 0


def allocate(total, strata):
    if not _valid(total) or any(not _valid(w) or not _valid(c) for w,c in strata.values()):
        raise ValueError("nonnegative integer required")
    out = dict.fromkeys(strata, 0)
    active = {k for k,(w,c) in strata.items() if w and c}
    remain = min(total, sum(strata[k][1] for k in active))
    while active and remain:
        weight = sum(strata[k][0] for k in active)
        bound = {k for k in active if remain*strata[k][0] >= strata[k][1]*weight}
        if bound:
            for k in bound:
                out[k] = strata[k][1]
                remain -= out[k]
            active -= bound
            continue
        remainders = {}
        for k in active:
            out[k], remainders[k] = divmod(remain*strata[k][0], weight)
        extras = remain - sum(out[k] for k in active)
        for k in sorted(active, key=lambda k: (-remainders[k],k))[:extras]:
            out[k] += 1
        break
    return out
