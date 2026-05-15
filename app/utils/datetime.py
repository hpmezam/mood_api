from datetime import datetime, timezone, timedelta

ECUADOR_TZ = timezone(timedelta(hours=-5))

def to_ecuador_time(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ECUADOR_TZ)

def to_ecuador_str(dt: datetime, fmt="%Y-%m-%d %H:%M:%S") -> str:
    return to_ecuador_time(dt).strftime(fmt)