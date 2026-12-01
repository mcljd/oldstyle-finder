# oldstyle-finder

Watches eBay worldwide for old-style Cooper SK100 helmets and tells you when a new one is listed.

Every hour a GitHub Actions job searches ten eBay marketplaces (Canada, US, Ireland, UK,
Australia, Germany, France, Switzerland, Austria, Italy) through eBay's official Browse API,
newest listings first. Anything it has not seen before becomes a GitHub issue with photos,
which GitHub emails to you. The current list is shown in a small web app (photos, prices,
filters, a Hide button) that you can add to your phone's home screen, and in [FINDS.md](FINDS.md).

Canada and the US get extra, broader searches limited to items physically located there
("cooper helmet", "vintage hockey helmet", "old hockey helmet", "casque hockey vintage"),
because sellers there often do not know or mention the model.

Listings are sorted by title into three groups:

| Group | Meaning | Alert? |
|---|---|---|
| SK100 named | The title says SK100 / SK-100 / SK 100 | yes |
| Model not stated | "Old Cooper hockey helmet", or "vintage hockey helmet" with no brand at all. Check the photos: this is where the cheap ones are | yes |
| Other Cooper model | Title names SK600, SK2000, SK109… Kept in FINDS.md in case the seller is wrong | no |

## Setup

1. **Get eBay API keys (free).** Register at <https://developer.ebay.com>, then create a
   *Production* keyset under *Application Keys*. eBay will not enable the keyset until you
   answer its "Marketplace Account Deletion" question; choose the exemption for apps that
   do not store eBay user data. Approval of a new developer account can take a day.
2. **Add them to this repo** under *Settings → Secrets and variables → Actions*:
   `EBAY_CLIENT_ID` (the App ID) and `EBAY_CLIENT_SECRET` (the Cert ID).
3. **Merge this branch into `main`.** GitHub only runs schedules from the default branch.
4. **Run it once by hand**: *Actions → scan → Run workflow*. The first run opens one issue
   summarising everything currently listed; after that you only hear about new listings.
5. Make sure you are *watching* the repo (top right, *Watch → All activity*) so issues reach your inbox.

### The app

The app is a web page published with GitHub Pages. On a free GitHub account Pages only works
for **public** repos, so either make this repo public (*Settings → General → Danger Zone →
Change visibility*; nothing in it is secret, the keys stay hidden, and Actions minutes become
unlimited) or upgrade to GitHub Pro. Either way the app's address is public: anyone with the
link can see the listings, which are public eBay listings anyway.

1. *Settings → Pages → Build and deployment → Source*: choose **GitHub Actions**.
2. *Actions → scan → Run workflow*.
3. Open `https://mcljd.github.io/oldstyle-finder/` and share that link with whoever is hunting
   with you. On iPhone: Share → *Add to Home Screen*. On Android: menu → *Add to Home screen*.

The app updates whenever the scanner finds a change. *Hide* is remembered per phone, so
hiding a listing on yours does not hide it for anyone else.

Optional phone push: install the [ntfy](https://ntfy.sh) app, subscribe to a hard-to-guess
topic name, and add it as the secret `NTFY_TOPIC`.

If every search fails, the run fails and GitHub emails you. A scanner that quietly finds
nothing looks the same as a quiet market, so failures are loud on purpose. The one exception
is before the eBay keys are added: runs then pass with a "NOT SCANNING" warning, so the app
can be published first, and the app says "No scan results yet".

## What this does not cover

eBay is the only marketplace here with a public API. Kijiji, Facebook Marketplace, DoneDeal,
Adverts.ie and SidelineSwap have none, forbid automated access in their terms, and block
requests from cloud servers, so a scraper for them would break often and silently. Use their
own saved-search alerts instead; it takes a few minutes and they are the likeliest places for
a Canadian garage find:

- **Kijiji** (Canada): search `cooper helmet`, all of Canada, then *Save search* with email alerts
- **Facebook Marketplace**: search `cooper helmet` and `vintage hockey helmet`, tap *Notify me*
- **DoneDeal** and **Adverts.ie** (Ireland): save searches for `cooper helmet` and `old style helmet`
- **SidelineSwap**: save a search for `cooper sk100`

## Tuning

- Searches and marketplaces: `config.json`.
- The app: `app/index.html` (one file, no build step).
- What counts as a match: `finder/classify.py`, with examples in `tests/test_finder.py`.
- Run the tests: `python3 -m unittest discover -s tests`

The job costs about 720 of a private repo's 2,000 free Actions minutes per month. eBay allows
5,000 API calls a day; the default config uses about 1,000.
