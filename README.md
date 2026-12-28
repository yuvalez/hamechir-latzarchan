# המחיר לצרחן

**Play: https://hamechir.pages.dev/**

A daily Hebrew game: guess the shelf price of 7 supermarket products, 30 seconds each, and find out which kind of shopper you are.

After the seven products comes a second daily game, סל ב־100: from those seven and five more, fill a basket worth as close to ₪100 as possible without going over. The main game's receipt stays closed until the basket is paid for or given up.

## Run it

```
pnpm install
pnpm dev          # add ?date=YYYY-MM-DD to play another published day (development only)
pnpm test         # game logic
python3 -m unittest discover -s pipeline -p 'test_*.py'
pnpm build        # static site in dist/, works from any folder on any host
```

## Keep it supplied

GitHub Actions (`.github/workflows/site.yml`) does this every night: downloads the prices, publishes the next 14 days, commits them and deploys to Cloudflare Pages. The old GitHub Pages address only forwards there (`old-address/`). Cloudflare needs the repository secrets `CLOUDFLARE_API_TOKEN` (permission: Cloudflare Pages, Edit) and `CLOUDFLARE_ACCOUNT_ID`. The run fails, and GitHub emails the owner, if the refresh fails or any of the next 7 days has no puzzle.

By hand: `pnpm prices`, then commit and push. Without a refresh for two weeks the game runs out of puzzles and shows "closed".
The current day's puzzle is never changed once it has been written.

## Comparing scores

`server/` is a small Cloudflare Worker with a D1 database. The game sends the day, the score and a random id made for that one game; no names, and addresses are not stored. After each product it also sends whether the guess was too low, too high or a perfect match, kept only as daily totals; the others' guesses are shown once there are three. The share of the day's players beaten is shown from 20 finished games, without saying how many played, and the number of games since launch from 100. All of these are real counts. `VITE_SCORES_URL` in `.env.production` is its address; when empty, the comparison is not shown.

```
cd server
npx wrangler d1 migrations apply latzarchan-scores --local && npx wrangler dev    # local
npx wrangler deploy                                                               # live
cd address && npx wrangler pages deploy --branch main                             # its public address, rarely changes
```

## How people play

`pnpm stats` prints the last 7 days (`pnpm stats 30` for 30): visits, returning players, how far they get, how they set prices, results and shares. Only daily totals are stored, nothing per player. The totals can be inflated by anyone who tries, so read them as trends. Needs `npx wrangler login`.

## Links that bring players

A shared result ends with a link like `?c=3-512-ab12`: puzzle number, score, and the start of that game's random id, so nobody is challenged by their own link. A friend who opens it the same day sees the score to beat, then who won. Tag links you post yourself with `?from=`: `whatsapp`, `facebook`, `instagram`, `tiktok`, `x` or `press` (the list is in `src/challenge.ts`). `pnpm stats` shows the visits each one brought.

The scores service refuses counts it does not know, along with everything sent with them. After adding a name, deploy `server/` before the site.

## Where things are

- `pipeline/chains.json`: the chains, one per day in rotation, and their branches, which take turns each time the chain's day comes; the first branch stands for the chain in the catalog and fills in when another has no recent prices. `python3 pipeline/fetch.py --all` checks that every branch still publishes prices. Not Eilat, where there is no VAT
- `pipeline/fetch.py`: downloads the full price files of the coming days' branches to `data/raw/` (not committed)
- `pipeline/names.py`: cleans label names, reads sizes, assigns categories
- `pipeline/catalog.py`: picks usable products, `data/catalog.json`
- `pipeline/images.py`: finds photos on Open Food Facts and its sister sites, `data/images.json`; products without a photo are never used
- `pipeline/schedule.py`: plans the year, `data/schedule.json`; `python3 pipeline/schedule.py 730` adds a second year without touching planned days, `--from 2027-01-05` plans that day and later ones again (then run `pipeline/build.py`)
- `pipeline/fresh.json`: hand-picked produce, fish, butchery (price per kilo, each chain's own code) and electricals; their photos are in `public/products/fresh`, credited in `data/credits.json` and `public/credits.html`
- `pipeline/build.py`: fills in current prices and swaps unavailable products for spares
  It also picks the five extra products of the basket game. Their prices are shown, so none of them, nor anything similar, is asked in the main game within 120 days (`SPOILER_GAP`); a day where no set works simply has no basket game
- `data/overrides.json` (optional): `{"<barcode>": {"name": "…", "size": "…", "cat": "…", "drop": true}}` corrects or removes a product
- `src/card.ts`: draws the animated GIF that is shared with a result, on the player's device
- `sprites/`: draws all pixel art; `python3 sprites/draw.py`, `python3 sprites/scenery.py` and `python3 sprites/card.py` (the link preview picture; its address in `index.html` must be a full one)

Prices come from the files chains must publish under Israel's food law. Product photos: Open Food Facts, CC BY-SA, and Wikimedia Commons (see `public/credits.html`).
