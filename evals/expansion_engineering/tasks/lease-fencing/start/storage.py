import sqlite3


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS jobs (job TEXT PRIMARY KEY, owner TEXT, "
               "epoch INTEGER NOT NULL, until INTEGER NOT NULL, done INTEGER NOT NULL)")
    return db
