from datetime import datetime, timezone


class SystemUtcClock:
    """Clock adapter returning current UTC time."""

    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)
