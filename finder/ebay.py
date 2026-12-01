"""eBay Browse API (official, free). https://developer.ebay.com/api-docs/buy/browse/overview.html"""
import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"
SCOPE = "https://api.ebay.com/oauth/api_scope"


def http_json(url, headers, data=None, tries=3):
    """GET/POST returning parsed JSON. Retries timeouts, 429 and 5xx."""
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            last = RuntimeError(f"HTTP {e.code}: {body}")
            if e.code != 429 and e.code < 500:
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last = RuntimeError(f"{type(e).__name__}: {e}")
        time.sleep(2 * (attempt + 1))
    raise last


def get_token(client_id, client_secret, fetch=http_json):
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    body = urllib.parse.urlencode({"grant_type": "client_credentials", "scope": SCOPE}).encode()
    out = fetch(TOKEN_URL, {"Authorization": "Basic " + basic,
                            "Content-Type": "application/x-www-form-urlencoded"}, body)
    return out["access_token"]


def search(token, query, market, limit=50, located=None, fetch=http_json):
    """Newest listings for `query` on one eBay marketplace, as normalised dicts.

    `located` is a two-letter country code: only items physically there are returned.
    """
    params = {"q": query, "limit": limit, "sort": "newlyListed"}
    if located:
        params["filter"] = "itemLocationCountry:" + located
    url = SEARCH_URL + "?" + urllib.parse.urlencode(params)
    out = fetch(url, {"Authorization": "Bearer " + token,
                      "X-EBAY-C-MARKETPLACE-ID": market})
    return [normalise(i, market) for i in out.get("itemSummaries", [])]


def normalise(item, market):
    price = item.get("price") or item.get("currentBidPrice") or {}
    options = item.get("buyingOptions") or []
    return {
        "id": "ebay:" + str(item.get("legacyItemId") or item["itemId"]),
        "source": market,
        "title": item.get("title", ""),
        "url": (item.get("itemWebUrl") or "").split("?")[0],
        "price": price.get("value"),
        "currency": price.get("currency"),
        "country": (item.get("itemLocation") or {}).get("country"),
        "image": (item.get("image") or {}).get("imageUrl"),
        "kind": "auction" if "AUCTION" in options else "buy now",
        "condition": item.get("condition"),
        "listed": (item.get("itemCreationDate") or "")[:10] or None,
    }
