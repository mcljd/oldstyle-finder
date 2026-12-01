"""python -m finder scan    -> search, update data/listings.json + FINDS.md, queue alerts
   python -m finder notify  -> send the queued alerts (run after the state is pushed)"""
import json
import os
import sys
from datetime import datetime, timezone

from . import ebay, notify, report, store
from .classify import MATCH, POSSIBLE, classify

STATE = "data/listings.json"
PAGE = "FINDS.md"
QUEUE = os.environ.get("ALERT_QUEUE", "alerts.json")


def collect(config, token, search=None):
    search = search or ebay.search
    """Run every search. Returns (relevant items by id, per-search log lines, failures)."""
    found, log, failed = {}, [], 0
    for s in config["searches"]:
        for market in s["markets"]:
            where = market + (f" (in {s['located']})" if s.get("located") else "")
            try:
                items = search(token, s["q"], market, config["results_per_search"], s.get("located"))
            except Exception as e:  # one bad search must not sink the run
                failed += 1
                log.append(f"FAILED {where} {s['q']!r}: {e}")
                continue
            kept = 0
            for item in items:
                tier = classify(item["title"])
                if tier:
                    kept += 1
                    found.setdefault(item["id"], dict(item, tier=tier))
            log.append(f"ok {where} {s['q']!r}: {len(items)} results, {kept} relevant")
    return found, log, failed


def scan():
    cid, secret = os.environ.get("EBAY_CLIENT_ID"), os.environ.get("EBAY_CLIENT_SECRET")
    if not (cid and secret):
        sys.exit("EBAY_CLIENT_ID / EBAY_CLIENT_SECRET are not set. See README: 'Setup'.")
    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)
    found, log, failed = collect(config, ebay.get_token(cid, secret))
    print("\n".join(log))
    total = sum(len(s["markets"]) for s in config["searches"])

    today = datetime.now(timezone.utc).date().isoformat()
    baseline = not os.path.exists(STATE)
    state = store.load(STATE)
    new = store.merge(state, found.values(), today, config["forget_days"])
    store.save(STATE, state)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(report.finds_page(state, today, config["show_days"]))

    alertable = [i for i in new if i["tier"] in (MATCH, POSSIBLE)]
    with open(QUEUE, "w", encoding="utf-8") as f:
        json.dump({"baseline": baseline, "items": alertable}, f)

    summary = (f"{total - failed}/{total} searches ok, {len(found)} relevant listings, "
               f"{len(new)} new ({len(alertable)} worth an alert)")
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(summary + "\n\n```\n" + "\n".join(log) + "\n```\n")
    if failed == total:
        sys.exit("Every search failed, so this run saw nothing.")
    if failed:
        print(f"::warning::{failed} of {total} searches failed; see the log above")


def send():
    with open(QUEUE, encoding="utf-8") as f:
        queue = json.load(f)
    if not queue["items"]:
        print("nothing new")
        return
    title, body = report.alert(queue["items"], queue["baseline"])
    sent = [name for name, ok in (("github issue", notify.github_issue(title, body)),
                                  ("ntfy", notify.ntfy(title, queue["items"]))) if ok]
    print(f"{title} -> {', '.join(sent) or 'no channel configured'}")


if __name__ == "__main__":
    {"scan": scan, "notify": send}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
