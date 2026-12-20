from dataclasses import dataclass
from datetime import date, time
from pathlib import Path
from zoneinfo import ZoneInfo
import os


@dataclass(frozen=True)
class Config:
    guild_id: int
    database: Path
    end_date: date
    timezone: ZoneInfo
    slots: tuple[time, ...]
    daily_limit: int
    batch_size: int
    cards: bool

    @classmethod
    def from_env(cls):
        guild_id = int(os.environ["DISCORD_GUILD_ID"])
        end = date.fromisoformat(os.environ["CAMPAIGN_END_DATE"])
        slots = tuple(
            sorted(
                time.fromisoformat(s.strip())
                for s in os.getenv("DELIVERY_TIMES", "12:00,18:00").split(",")
            )
        )
        limit = int(os.getenv("DAILY_DELIVERY_LIMIT", "50"))
        batch = int(os.getenv("DELIVERY_BATCH_SIZE", "25"))
        if guild_id <= 0 or not 1 <= limit <= 1500 or not 1 <= batch <= 50:
            raise ValueError("Invalid guild ID, daily limit or batch size (1–50).")
        if (
            not slots
            or len(set(slots)) != len(slots)
            or any(t.second or t.microsecond or t.tzinfo for t in slots)
        ):
            raise ValueError("Use distinct local HH:MM delivery times.")
        if any(
            (b.hour * 60 + b.minute) - (a.hour * 60 + a.minute) < 15
            for a, b in zip(slots, slots[1:])
        ):
            raise ValueError("Separate deliveries by at least 15 minutes.")
        cards = os.getenv("RENDER_CARDS", "true").lower()
        if cards not in ("true", "false"):
            raise ValueError("RENDER_CARDS must be true or false.")
        return cls(
            guild_id,
            Path(os.getenv("DATABASE_PATH", "data/holiday.db")),
            end,
            ZoneInfo(os.getenv("DELIVERY_TIMEZONE", "UTC")),
            slots,
            limit,
            batch,
            cards == "true",
        )
