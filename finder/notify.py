"""Where alerts go: a GitHub issue (GitHub then emails you) and, optionally, an ntfy.sh push."""
import json
import os
import urllib.request


def github_issue(title, body):
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if not (repo and token):
        return False
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues",
        data=json.dumps({"title": title, "body": body}).encode(),
        headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                 "User-Agent": "oldstyle-finder"})
    urllib.request.urlopen(req, timeout=30).close()
    return True


def ntfy(title, items):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return False
    lines = "\n".join(f"{i['title'][:70]} - {i.get('price') or '?'} {i.get('currency') or ''}"
                      for i in items[:8])
    req = urllib.request.Request(
        "https://ntfy.sh/" + topic, data=lines.encode(),
        headers={"Title": title.encode("ascii", "ignore").decode(), "Click": items[0]["url"],
                 "Tags": "ice_hockey"})
    urllib.request.urlopen(req, timeout=30).close()
    return True
