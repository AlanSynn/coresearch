from contextlib import closing
from storage import connect


def _ttl(ttl):
    if ttl <= 0:
        raise ValueError("ttl must be positive")


def claim(path, job, owner, now, ttl):
    _ttl(ttl)
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT epoch, until, done FROM jobs WHERE job=?", (job,)).fetchone()
        if row and (row[2] or now < row[1]):
            return None
        epoch = row[0] + 1 if row else 1
        db.execute("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,0)", (job, owner, epoch, now + ttl))
        return epoch


def renew(path, job, owner, epoch, now, ttl):
    _ttl(ttl)
    with closing(connect(path)) as db, db:
        return bool(db.execute("UPDATE jobs SET until=? WHERE job=? AND owner=? AND epoch=? "
                               "AND done=0 AND until>?", (now + ttl, job, owner, epoch, now)).rowcount)


def finish(path, job, owner, epoch, now):
    with closing(connect(path)) as db, db:
        return bool(db.execute("UPDATE jobs SET done=1 WHERE job=? AND owner=? AND epoch=? "
                               "AND done=0 AND until>?", (job, owner, epoch, now)).rowcount)
