def attribute(spans):
    spans = list(spans)
    durations = {s["id"]:s["end"]-s["start"] for s in spans}
    exclusive = durations.copy()
    for s in spans:
        if s["parent"] in exclusive:
            exclusive[s["parent"]] -= durations[s["id"]]
    labels = {}
    for s in spans:
        labels[s["label"]] = exclusive[s["id"]]
    return {i:(v,exclusive[i]) for i,v in durations.items()},labels
