def dispatch(tasks, done, running, capacity):
    done, running = set(done), set(running)
    if done & running or not (done | running) <= tasks.keys():
        raise ValueError("invalid state")
    free = capacity - sum(tasks[x]["slots"] for x in running)
    if free < 0:
        raise ValueError("overcommitted")
    children = {key: [] for key in tasks}
    incoming = {}
    for key, task in tasks.items():
        incoming[key] = len(task["deps"])
        for parent in task["deps"]:
            if parent not in tasks:
                raise ValueError("unknown dependency")
            children[parent].append(key)
    stack = [key for key, count in incoming.items() if not count]
    order = []
    while stack:
        key = stack.pop()
        order.append(key)
        for child in children[key]:
            incoming[child] -= 1
            if incoming[child] == 0:
                stack.append(child)
    if len(order) != len(tasks):
        raise ValueError("cyclic graph")
    rank = {}
    for key in reversed(order):
        rank[key] = tasks[key]["time"] + max((rank[c] for c in children[key]), default=0)
    ready = [k for k, t in tasks.items() if k not in done | running and set(t["deps"]) <= done]
    result = []
    for key in sorted(ready, key=lambda k: (-rank[k], k)):
        slots = tasks[key]["slots"]
        if slots <= free:
            result.append(key)
            free -= slots
    return result
