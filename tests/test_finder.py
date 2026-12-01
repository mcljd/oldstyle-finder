import json
import os
import tempfile
import unittest
from unittest import mock

from finder import __main__ as cli
from finder import ebay, report, store
from finder.classify import MATCH, OTHER, POSSIBLE, classify


class Classify(unittest.TestCase):
    def test_titles(self):
        cases = {
            "Vintage 70s Cooper SK100 Hockey Hurling Skateboard Helmet": MATCH,
            "cooper sk-100 helmet white": MATCH,
            "Cooper SK 100 JR casque": MATCH,
            "SELTEN VTG WEISS KANADIEN CH30 SK100JR STIL HOCKEY HELM": MATCH,
            "Old Cooper hockey helmet, garage find": POSSIBLE,
            "Casque de hockey Cooper vintage": POSSIBLE,
            "Old style hurling helmet": POSSIBLE,
            "Vintage hockey helmet white 1970s": POSSIBLE,
            "Vieux casque de hockey": POSSIBLE,
            "Vintage CCM hockey helmet": None,
            "Vintage Jofa 235 hockey helmet Gretzky": None,
            "Hockey helmet senior medium": None,
            "Cooper SK2000 S Red & Blue Vintage Hockey Helmet": OTHER,
            "Cooper SK600 helmet": OTHER,
            "Cooper SK1000 helmet": OTHER,
            "Cooper SK109 hurling helmet new": OTHER,
            "Cooper goalie helmet mask vintage": None,
            "Mini Cooper helmet bag": None,
            "Cooper hockey gloves vintage": None,
            "Mycro hurling helmet": None,
            "1975 Cooper helmet hockey card": None,
            "": None,
        }
        for title, want in cases.items():
            self.assertEqual(classify(title), want, title)


def item(n, title, **kw):
    return dict({"itemId": f"v1|{n}|0", "legacyItemId": str(n), "title": title,
                 "price": {"value": "80.00", "currency": "CAD"},
                 "itemWebUrl": f"https://www.ebay.ca/itm/{n}?hash=x",
                 "itemLocation": {"country": "CA"}, "buyingOptions": ["FIXED_PRICE"],
                 "image": {"imageUrl": f"https://i.ebayimg.com/{n}.jpg"}}, **kw)


class Ebay(unittest.TestCase):
    def test_token_and_search_requests(self):
        calls = []

        def fetch(url, headers, data=None):
            calls.append((url, headers, data))
            return {"access_token": "T"} if data else {"itemSummaries": [item(1, "Cooper SK100")]}

        self.assertEqual(ebay.get_token("id", "secret", fetch), "T")
        self.assertEqual(calls[0][1]["Authorization"], "Basic aWQ6c2VjcmV0")
        self.assertIn(b"grant_type=client_credentials", calls[0][2])
        got = ebay.search("T", "cooper sk100", "EBAY_CA", 50, None, fetch)
        self.assertIn("q=cooper+sk100", calls[1][0])
        self.assertIn("sort=newlyListed", calls[1][0])
        self.assertEqual(calls[1][1]["X-EBAY-C-MARKETPLACE-ID"], "EBAY_CA")
        self.assertNotIn("filter=", calls[1][0])
        ebay.search("T", "cooper helmet", "EBAY_CA", 50, "CA", fetch)
        self.assertIn("filter=itemLocationCountry%3ACA", calls[2][0])
        self.assertEqual(got[0]["id"], "ebay:1")
        self.assertEqual(got[0]["url"], "https://www.ebay.ca/itm/1")
        self.assertEqual((got[0]["price"], got[0]["currency"], got[0]["country"]), ("80.00", "CAD", "CA"))

    def test_auction_without_price_and_empty_result(self):
        raw = item(2, "x", buyingOptions=["AUCTION"], currentBidPrice={"value": "5.00", "currency": "USD"})
        del raw["price"]
        n = ebay.normalise(raw, "EBAY_US")
        self.assertEqual((n["price"], n["kind"]), ("5.00", "auction"))
        self.assertEqual(ebay.search("T", "q", "EBAY_IE", fetch=lambda *a: {"total": 0}), [])


class Store(unittest.TestCase):
    def test_merge_reports_each_listing_once_and_forgets_old(self):
        state = {}
        a = {"id": "ebay:1", "price": "80", "currency": "CAD"}
        self.assertEqual(len(store.merge(state, [a], "2026-01-01")), 1)
        self.assertEqual(store.merge(state, [dict(a, price="70")], "2026-01-02"), [])
        self.assertEqual((state["ebay:1"]["price"], state["ebay:1"]["first_seen"],
                          state["ebay:1"]["last_seen"]), ("70", "2026-01-01", "2026-01-02"))
        store.merge(state, [], "2026-12-01")
        self.assertEqual(state, {})


class EndToEnd(unittest.TestCase):
    def run_scan(self, results):
        def search(token, q, market, limit, located=None):
            if market == "EBAY_FR":
                raise RuntimeError("HTTP 500")
            return [ebay.normalise(r, market) for r in results]
        with mock.patch.object(ebay, "get_token", return_value="T"), \
             mock.patch.object(ebay, "search", search), \
             mock.patch.dict(os.environ, {"EBAY_CLIENT_ID": "a", "EBAY_CLIENT_SECRET": "b"}):
            cli.scan()
        return json.load(open("alerts.json"))

    def test_two_runs(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config = open(os.path.join(here, "config.json")).read()
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            os.chdir(tmp)
            try:
                open("config.json", "w").write(config)
                first = [item(1, "Cooper SK100 helmet"), item(2, "Cooper SK600 helmet"),
                         item(3, "Cooper hockey stick")]
                q = self.run_scan(first)
                self.assertTrue(q["baseline"])
                self.assertEqual([i["id"] for i in q["items"]], ["ebay:1"])  # SK600 listed, not alerted
                self.assertEqual(sorted(json.load(open("data/listings.json"))), ["ebay:1", "ebay:2"])
                page = open("FINDS.md").read()
                self.assertIn("[Cooper SK100 helmet](https://www.ebay.ca/itm/1)", page)
                self.assertNotIn("stick", page)

                q = self.run_scan(first + [item(4, "Old Cooper | hockey helmet")])
                self.assertFalse(q["baseline"])
                self.assertEqual([i["id"] for i in q["items"]], ["ebay:4"])
                title, body = report.alert(q["items"], q["baseline"])
                self.assertIn("Old Cooper", title)
                self.assertIn("Old Cooper / hockey helmet", body)  # pipe must not break the table
                self.assertIn('<img src="https://i.ebayimg.com/4.jpg"', body)

                self.assertEqual(self.run_scan(first)["items"], [])
            finally:
                os.chdir(cwd)

    def test_missing_keys_stop_the_run(self):
        with mock.patch.dict(os.environ, {}, clear=True), self.assertRaises(SystemExit) as e:
            cli.scan()
        self.assertIn("EBAY_CLIENT_ID", str(e.exception.code))


if __name__ == "__main__":
    unittest.main()
