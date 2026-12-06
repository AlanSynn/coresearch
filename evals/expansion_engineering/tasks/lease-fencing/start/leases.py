from storage import connect


def claim(path, job, owner, now, ttl):
    db = connect(path)
    with db:
        row = db.execute("SELECT owner, epoch, until, done FROM jobs WHERE job=?", (job,)).fetchone()
        if row and (row[3] or row[2] > now and row[0] != owner):
            return None
        epoch = row[1] if row else 1
        db.execute("INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,0)", (job, owner, epoch, now + ttl))
    return epoch


def renew(path, job, owner, epoch, now, ttl):
    db = connect(path)
    with db:
        return bool(db.execute("UPDATE jobs SET until=? WHERE job=? AND owner=? AND done=0",
                               (now + ttl, job, owner)).rowcount)


def finish(path, job, owner, epoch, now):
    db = connect(path)
    with db:
        return bool(db.execute("UPDATE jobs SET done=1 WHERE job=? AND owner=? AND done=0",
                               (job, owner)).rowcount)
