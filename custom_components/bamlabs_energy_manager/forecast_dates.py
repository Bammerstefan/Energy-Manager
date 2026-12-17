"""Calendar-day totals for end-stamped hourly forecasts."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

def daily_totals(hours, timezone, now):
    tz = ZoneInfo(timezone)
    today = now.astimezone(tz).date()
    result = {}
    for offset in range(7):
        day = today + timedelta(days=offset)
        start = int(datetime.combine(day, datetime.min.time(), tz).timestamp())
        end = int(datetime.combine(day + timedelta(days=1), datetime.min.time(), tz).timestamp())
        stamps = range(start + 3600, end + 1, 3600)
        if all(str(t) in hours for t in stamps):
            result[day.isoformat()] = round(sum(hours[str(t)]['p'] for t in stamps), 2)
    return result
