from datetime import datetime


def due_slot(now: datetime, slots, end_date, grace_minutes=10):
    """At most one slot; no catch-up notification bursts after downtime."""
    if now.date() > end_date:
        return None
    minute = now.hour * 60 + now.minute
    for t in reversed(slots):
        if 0 <= minute - (t.hour * 60 + t.minute) < grace_minutes:
            return f"{now.date().isoformat()}T{t:%H:%M}"
    return None
