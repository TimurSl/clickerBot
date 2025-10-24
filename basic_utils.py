import json
import math
from config import NORMAL_NAME, FAST_NAME, SUPER_NAME, EXP_NAME

with open("strings.json", "r", encoding="utf-8") as f:
    _STR = json.load(f)

def STR(key: str) -> str:
    return _STR.get(key, key)

def human_time_left(seconds: int) -> str:
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    parts = []
    if h: parts.append(f"{h} ч")
    if m: parts.append(f"{m} мин")
    if s or not parts: parts.append(f"{s} сек")
    return " ".join(parts)

def format_with_names(template: str, **kwargs) -> str:
    base = {
        "normal_name": NORMAL_NAME,
        "fast_name": FAST_NAME,
        "super_name": SUPER_NAME,
        "exp_name": EXP_NAME
    }
    base.update(kwargs)
    return template.format(**base)
