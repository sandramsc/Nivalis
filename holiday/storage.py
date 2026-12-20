"""Single-guild, single-campaign database. Claims precede network delivery."""

from contextlib import contextmanager
from pathlib import Path
import random
import sqlite3

from .letters import generate_letters


class Store:
    def __init__(self, path: Path, guild_id: int):
        self.path = Path(path)
        self.guild_id = str(guild_id)

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(self.path, timeout=15)
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS letters (id INTEGER PRIMARY KEY, body TEXT UNIQUE NOT NULL, member_id TEXT UNIQUE)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS optouts (member_id TEXT PRIMARY KEY)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS queue (member_id TEXT PRIMARY KEY, priority INTEGER NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS slots (slot TEXT PRIMARY KEY, day TEXT NOT NULL)"
            )
            db.execute(
                """CREATE TABLE IF NOT EXISTS invites (
                member_id TEXT PRIMARY KEY, slot TEXT NOT NULL, day TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('reserved','sent','uncertain'))
            )"""
            )
            row = db.execute("SELECT value FROM settings WHERE key='guild'").fetchone()
            if row and row[0] != self.guild_id:
                raise ValueError("Database belongs to another Discord server.")
            db.execute(
                "INSERT OR IGNORE INTO settings VALUES ('guild',?)", (self.guild_id,)
            )
            db.execute("INSERT OR IGNORE INTO settings VALUES ('state','idle')")
            pool = generate_letters()
            random.SystemRandom().shuffle(pool)
            db.executemany(
                "INSERT OR IGNORE INTO letters(body) VALUES (?)", ((x,) for x in pool)
            )

    def settings(self):
        with self.transaction() as db:
            return dict(db.execute("SELECT key,value FROM settings"))

    def set_settings(self, **values):
        with self.transaction() as db:
            db.executemany(
                "INSERT OR REPLACE INTO settings VALUES (?,?)",
                ((key, str(value)) for key, value in values.items()),
            )

    def letter(self, member_id):
        member = str(member_id)
        with self.transaction() as db:
            existing = db.execute(
                "SELECT body FROM letters WHERE member_id=?", (member,)
            ).fetchone()
            if existing:
                return existing[0]
            row = db.execute(
                "SELECT id,body FROM letters WHERE member_id IS NULL ORDER BY id LIMIT 1"
            ).fetchone()
            if not row:
                return None
            db.execute("UPDATE letters SET member_id=? WHERE id=?", (member, row[0]))
            return row[1]

    def optout(self, member_id):
        with self.transaction() as db:
            db.execute("INSERT OR IGNORE INTO optouts VALUES (?)", (str(member_id),))

    def slot_used(self, slot):
        with self.transaction() as db:
            return (
                db.execute("SELECT 1 FROM slots WHERE slot=?", (slot,)).fetchone()
                is not None
            )

    def claim(self, eligible_ids, slot, day, daily_limit, batch_size):
        """Reconcile the persistent queue and reserve one slot and its recipients atomically.

        A crash after reservation never causes automatic redelivery. A reserved
        member might therefore miss an invitation; their mailbox remains open.
        """
        ids = sorted({str(i) for i in eligible_ids})
        with self.transaction() as db:
            state = db.execute(
                "SELECT value FROM settings WHERE key='state'"
            ).fetchone()
            if not state or state[0] != "running":
                return [], False
            if db.execute("SELECT 1 FROM slots WHERE slot=?", (slot,)).fetchone():
                return [], False
            db.execute("CREATE TEMP TABLE eligible (member_id TEXT PRIMARY KEY)")
            db.executemany("INSERT INTO eligible VALUES (?)", ((i,) for i in ids))
            db.execute(
                "DELETE FROM queue WHERE member_id NOT IN (SELECT member_id FROM eligible)"
            )
            db.execute(
                "INSERT OR IGNORE INTO queue SELECT member_id,random() FROM eligible"
            )
            db.execute(
                "DELETE FROM queue WHERE member_id IN (SELECT member_id FROM optouts UNION SELECT member_id FROM invites UNION SELECT member_id FROM letters WHERE member_id IS NOT NULL)"
            )
            remaining = db.execute("SELECT count(*) FROM queue").fetchone()[0]
            db.execute("INSERT INTO slots VALUES (?,?)", (slot, day))
            if not remaining:
                db.execute("UPDATE settings SET value='complete' WHERE key='state'")
                return [], True
            used = db.execute(
                "SELECT count(*) FROM invites WHERE day=?", (day,)
            ).fetchone()[0]
            n = max(0, min(daily_limit - used, batch_size, remaining))
            chosen = [
                r[0]
                for r in db.execute(
                    "SELECT member_id FROM queue ORDER BY priority, member_id LIMIT ?",
                    (n,),
                )
            ]
            db.executemany(
                "INSERT INTO invites VALUES (?,?,?,'reserved')",
                ((i, slot, day) for i in chosen),
            )
            db.executemany(
                "DELETE FROM queue WHERE member_id=?", ((i,) for i in chosen)
            )
            return [int(i) for i in chosen], False

    def finish(self, slot, success):
        with self.transaction() as db:
            db.execute(
                "UPDATE invites SET state=? WHERE slot=? AND state='reserved'",
                ("sent" if success else "uncertain", slot),
            )

    def status(self):
        with self.transaction() as db:
            count = lambda sql: db.execute(sql).fetchone()[0]
            return {
                "letters": count(
                    "SELECT count(*) FROM letters WHERE member_id IS NOT NULL"
                ),
                "optouts": count("SELECT count(*) FROM optouts"),
                "sent": count("SELECT count(*) FROM invites WHERE state='sent'"),
                "uncertain": count("SELECT count(*) FROM invites WHERE state!='sent'"),
                "queued": count("SELECT count(*) FROM queue"),
            }
