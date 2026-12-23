"""Print how people play. `pnpm stats` for the last 7 days, `pnpm stats 30` for 30; needs `npx wrangler login`."""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

SHOPPERS = ("cashier", "coupons", "hungry", "milk", "tourist", "nostalgic", "screamer", "phone")

SOURCES = ("challenge", "basket", "whatsapp", "facebook", "instagram", "tiktok", "x", "press")


def share(part: int, whole: int) -> str:
    return f"{part:>6}  {part / whole:>4.0%}" if whole else f"{part:>6}     -"


def report(rows: list[dict]) -> str:
    days: dict[str, dict[str, int]] = {}
    total: dict[str, int] = {}
    for r in rows:
        days.setdefault(r["day"], {})[r["name"]] = r["n"]
        total[r["name"]] = total.get(r["name"], 0) + r["n"]
    if not days:
        return "Nothing recorded in this period."

    def finished(d: dict[str, int]) -> int:
        return sum(d.get(f"result_{s}", 0) for s in SHOPPERS)

    get = lambda name: total.get(name, 0)
    out = ["Day         Visits  Returning  Started  Finished  Shared"]
    for day, d in sorted(days.items()):
        out.append(f"{day}  {d.get('visit', 0):>6}  {d.get('returning', 0):>9}  {d.get('item1', 0):>7}  {finished(d):>8}  {d.get('share_done', 0):>6}")
    started, done = get("item1"), finished(total)
    out += ["", "How far they get (of those who started)"]
    out += [f"  item {i}     {share(get(f'item{i}'), started)}" for i in range(1, 8)] + [f"  finished   {share(done, started)}"]
    guesses = sum(get(f"lock_{m}") for m in ("slider", "buttons", "typed"))
    out += ["", "Guesses: what set the final price"]
    out += [f"  {m:<9}  {share(get(f'lock_{m}'), guesses)}" for m in ("slider", "buttons", "typed")]
    out += [f"  perfect    {share(get('perfect'), guesses)}", f"  timed out  {share(get('timeout'), guesses + get('timeout'))}"]
    if guesses:
        out.append(f"  average time to guess: {get('seconds') / guesses:.1f} seconds")
    out += ["", "Buyers"] + [f"  {s:<9}  {share(get(f'result_{s}'), done)}" for s in SHOPPERS]
    out += ["", f"Share button tapped {get('share_tap')}, completed {get('share_done')}. Instructions opened {get('help')}."]
    if any(get(f"from_{s}") for s in SOURCES):
        out += ["", "Links that brought visits (of all visits)"]
        out += [f"  {s:<9}  {share(get(f'from_{s}'), get('visit'))}" for s in SOURCES if get(f"from_{s}")]
        if get("share_done"):
            out.append(f"  visits per shared result: {get('from_challenge') / get('share_done'):.1f}")
        out.append(f"  challenges played {get('duel_done')}, won {get('duel_win')}")
    if get("duel_expired"):
        out.append(f"  challenge links opened after their day: {get('duel_expired')}")
    if get("more_stopper") or get("more_shem") or get("more_tikun"):
        out += ["", f"Taps on the other games: Stopper Star {get('more_stopper')}, Shem Hamischak {get('more_shem')}, Tikun Lahok {get('more_tikun')}"]
    if get("cart_open"):
        out += ["", "Basket game (of those who finished the main one)", f"  opened     {share(get('cart_open'), done)}",
                f"  finished   {share(get('cart_done'), done)}", "Of the finished baskets",
                f"  95 to 100  {share(get('cart_win'), get('cart_done'))}", f"  shared     {share(get('cart_share'), get('cart_done'))}"]
    return "\n".join(out)


def main() -> None:
    args = [a for a in sys.argv[1:] if a.isdigit()]
    where = "--local" if "--local" in sys.argv else "--remote"
    since = dt.datetime.now(ZoneInfo("Asia/Jerusalem")).date() - dt.timedelta(days=int(args[0]) - 1 if args else 6)
    p = subprocess.run(["npx", "-y", "wrangler@4.176.0", "d1", "execute", "latzarchan-scores", where, "--json", "--command",
                        f"SELECT day, name, n FROM events WHERE day >= '{since}'"],
                       cwd=Path(__file__).parent, capture_output=True, text=True)
    if p.returncode:
        sys.exit(p.stdout + p.stderr)
    print(report(json.loads(p.stdout)[0]["results"]))


if __name__ == "__main__":
    main()
