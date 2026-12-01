"""Markdown output: the FINDS.md page and the body of alert issues."""
from datetime import date, timedelta

from .classify import MATCH, OTHER, POSSIBLE

HEADINGS = [
    (MATCH, "SK100 named in the title"),
    (POSSIBLE, "Cooper helmet, model not stated — check the photos"),
    (OTHER, "Other Cooper models (listed in case the seller got it wrong)"),
]


def cell(text):
    return str(text or "").replace("|", "/").replace("\n", " ").strip()


def price(item):
    return f"{item['price']} {item['currency']}" if item.get("price") else "?"


def table(items, thumbs=False):
    head = "| First seen | Listing | Price | Where | Type |"
    rule = "|---|---|---|---|---|"
    if thumbs:
        head, rule = "| |" + head[1:], "|---" + rule
    rows = [head, rule]
    for i in sorted(items, key=lambda i: (i["first_seen"], i["id"]), reverse=True):
        row = (f"| {i['first_seen']} | [{cell(i['title'])}]({i['url']}) | {price(i)} "
               f"| {cell(i.get('country'))} via {i['source'].replace('EBAY_', 'eBay ')} | {i['kind']} |")
        if thumbs:
            img = f'<img src="{i["image"]}" width="110">' if i.get("image") else ""
            row = f"| {img} " + row
        rows.append(row)
    return "\n".join(rows)


def finds_page(state, today, show_days=3):
    cutoff = (date.fromisoformat(today) - timedelta(days=show_days)).isoformat()
    live = [i for i in state.values() if i["last_seen"] >= cutoff]
    out = ["# Current finds", "",
           "Rewritten by the scanner whenever something changes. A listing drops off "
           f"once it has not appeared in a search for {show_days} days.", ""]
    for tier, heading in HEADINGS:
        items = [i for i in live if i["tier"] == tier]
        out += [f"## {heading} ({len(items)})", "", table(items) if items else "_Nothing right now._", ""]
    return "\n".join(out)


def alert(new, baseline=False, cap=25):
    """(title, markdown body) for an alert about `new` listings."""
    order = {MATCH: 0, POSSIBLE: 1}
    new = sorted(new, key=lambda i: order[i["tier"]])
    named = sum(i["tier"] == MATCH for i in new)
    if baseline:
        title = f"Scanner is live: {len(new)} listings on the first sweep ({named} name the SK100)"
    elif len(new) == 1:
        title = f"New: {new[0]['title'][:90]} — {price(new[0])}"
    else:
        title = f"{len(new)} new listings ({named} name the SK100)"
    body = [table(new[:cap], thumbs=True)]
    if len(new) > cap:
        body.append(f"\n…and {len(new) - cap} more in FINDS.md.")
    body.append("\nOnly titles are checked. Confirm the model from the photos before bidding.")
    return title, "\n".join(body)
