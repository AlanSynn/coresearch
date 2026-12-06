def dispatch(tasks, done, running, capacity):
    free = capacity - len(running)
    selected = []
    for name, row in tasks.items():
        if name in done or name in running or not set(row["deps"]) <= set(done) | set(selected):
            continue
        if row["slots"] <= free:
            selected.append(name)
            free -= row["slots"]
    return selected
