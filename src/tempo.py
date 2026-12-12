from math import ceil
from statistics import median


def number(value, default):
    try:
        return min(300, max(20, int(value)))
    except (ValueError, TypeError):
        return default


def evidence(note, data):
    lo = number(note["StartBPM"], 60)
    hi = number(note["TargetBPM"], 120)
    clean = data.get("clean", {})
    days = sorted(clean, key=int)[-3:]
    if len(days) < 2 or hi <= lo:
        return None
    bpm = sorted((clean[d] for d in days), reverse=True)[1]
    return max(0, min(1, (bpm - lo) / (hi - lo)))


def effective_days(days, own, peers):
    if own is None or len(peers) < 2:
        return days
    penalty = min(.5, max(0, 2 * (median(peers) - own)))
    return max(1, ceil(days * (1 - penalty)))

