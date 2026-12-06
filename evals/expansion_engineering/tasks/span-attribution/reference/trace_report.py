def attribute(spans):
    nodes = {}
    for s in spans:
        if s["id"] in nodes or s["end"] < s["start"]:
            raise ValueError("duplicate id or inverted interval")
        nodes[s["id"]] = s
    children = {k: [] for k in nodes}
    for k,s in nodes.items():
        p = s["parent"]
        if p is None:
            continue
        if p not in nodes:
            raise ValueError("missing parent")
        parent = nodes[p]
        if s["lane"] == parent["lane"]:
            if not (parent["start"] <= s["start"] <= s["end"] <= parent["end"]):
                raise ValueError("child outside parent")
            children[p].append((s["start"],s["end"]))
    visited = set()
    for k in nodes:
        chain = set()
        while k is not None and k not in visited:
            if k in chain:
                raise ValueError("parent cycle")
            chain.add(k)
            k = nodes[k]["parent"]
        visited.update(chain)
    by_id, by_label = {}, {}
    for k,s in nodes.items():
        covered, right = 0, s["start"]
        for a,b in sorted(children[k]):
            covered += max(0, b-max(a,right))
            right = max(right,b)
        inclusive = s["end"]-s["start"]
        exclusive = inclusive-covered
        by_id[k] = inclusive,exclusive
        label = s["label"]
        by_label[label] = by_label.get(label,0)+exclusive
    return by_id,by_label
