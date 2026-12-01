"""The memory of what has already been seen, kept as a JSON file in the repo."""
import json
import os
from datetime import date, timedelta


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(path, state):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def merge(state, items, today, forget_days=180):
    """Fold this run's items into `state`. Returns the ones never seen before.

    last_seen is a date, not a timestamp, so an unchanged listing produces at
    most one file change (and one commit) per day.
    """
    new = []
    for item in items:
        old = state.get(item["id"])
        if old is None:
            state[item["id"]] = dict(item, first_seen=today, last_seen=today)
            new.append(state[item["id"]])
        else:
            old.update(last_seen=today, price=item["price"], currency=item["currency"])
    cutoff = (date.fromisoformat(today) - timedelta(days=forget_days)).isoformat()
    for key in [k for k, v in state.items() if v["last_seen"] < cutoff]:
        del state[key]
    return new
