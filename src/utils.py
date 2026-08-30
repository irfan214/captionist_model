import re

def timestamp_to_seconds(ts: str) -> float:
    """Converts HH:MM:SS.mmm to raw float seconds for MoviePy."""
    ts = ts.strip()
    try:
        return float(ts)
    except ValueError:
        pass
    
    parts = ts.split(":")
    if len(parts) == 3:
        return (float(parts[0]) * 3600) + (float(parts[1]) * 60) + float(parts[2])
    elif len(parts) == 2:
        return (float(parts[0]) * 60) + float(parts[1])
    else:
        return float(re.sub(r"[^\d.]", "", ts) or 0.0)

def seconds_to_timestamp(seconds: float) -> str:
    """Converts raw float seconds back to HH:MM:SS.mmm format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"