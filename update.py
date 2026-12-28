"""Refresh site/data.json from football-data.org.

    FOOTBALL_DATA_KEY=... python3 update.py [--round-end]

With --round-end, new results are saved only once a round of fixtures has finished.
Without it, every finished match is saved. If the data looks wrong, nothing is saved.
"""
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

DATA = Path(__file__).parent / "site" / "data.json"
URL = "https://api.football-data.org/v4/competitions/PL/matches?season=2026"
MOVED_DAYS = 10  # a match this far from the rest of its round counts in the round it was played alongside

# A word that picks out each club in football-data.org's names
CLUBS = {
    "Arsenal": "ARS", "Aston Villa": "AVL", "Bournemouth": "BOU", "Brentford": "BRE", "Brighton": "BHA",
    "Chelsea": "CHE", "Coventry": "COV", "Crystal Palace": "CRY", "Everton": "EVE", "Fulham": "FUL",
    "Hull": "HUL", "Ipswich": "IPS", "Leeds": "LEE", "Liverpool": "LIV", "Manchester City": "MCI",
    "Manchester United": "MUN", "Newcastle": "NEW", "Nottingham": "NFO", "Sunderland": "SUN", "Tottenham": "TOT",
}


def club(name):
    found = [code for word, code in CLUBS.items() if word in name]
    if len(found) != 1:
        raise ValueError(f"unknown club: {name}")
    return found[0]


def fetch():
    request = urllib.request.Request(URL, headers={"X-Auth-Token": os.environ["FOOTBALL_DATA_KEY"]})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)["matches"]


def convert(feed):
    """Return rows of [round, date, home, away, home goals, away goals] and the rounds that are complete."""
    games = []
    for m in feed:
        day = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/London")).date()
        games.append((m["matchday"], day, club(m["homeTeam"]["name"]), club(m["awayTeam"]["name"]), m["status"], m["score"]["fullTime"]))
    middle = {r: median(g[1].toordinal() for g in games if g[0] == r) for r in {g[0] for g in games}}
    rows, waiting, seen = [], set(), set()
    for r, day, home, away, status, score in games:
        if abs(day.toordinal() - middle[r]) > MOVED_DAYS:
            r = min(middle, key=lambda x: abs(day.toordinal() - middle[x]))
        row = [r, day.isoformat(), home, away]
        if status in ("FINISHED", "AWARDED"):
            row += [int(score["home"]), int(score["away"])]
        elif status not in ("POSTPONED", "SUSPENDED", "CANCELLED"):
            waiting.add(r)
        seen.add(r)
        rows.append(row)
    return sorted(rows), seen - waiting


def main():
    data = json.loads(DATA.read_text())
    feed = fetch()
    for m in feed:  # recent matches that the feed has not confirmed yet
        if m["status"] not in ("FINISHED", "AWARDED") and datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")) < datetime.now(timezone.utc):
            print("Not final:", m["utcDate"], m["homeTeam"]["name"], "v", m["awayTeam"]["name"], m["status"], m["score"]["fullTime"], "last updated", m.get("lastUpdated"))
    rows, complete = convert(feed)
    known = {(m[2], m[3]): m[4:] for m in data["matches"] if len(m) == 6}
    before = set(known)
    after = {(m[2], m[3]) for m in rows if len(m) == 6}
    if len({(m[2], m[3]) for m in rows}) != 380:
        sys.exit("Expected 380 fixtures. Nothing saved.")
    lost = before - after
    if len(lost) > 10:
        sys.exit(f"{len(lost)} matches lost their scores. Nothing saved.")
    if lost:  # the free feed sometimes answers with slightly older data
        print(f"Keeping the saved scores for {sorted(lost)}.")
        for m in rows:
            if (m[2], m[3]) in lost:
                m += known[m[2], m[3]]
        after |= lost
    if "--round-end" in sys.argv and not any(m[0] in complete and (m[2], m[3]) not in before for m in rows if len(m) == 6):
        print("No newly finished round.")
        return
    data["matches"] = rows
    data["updated"] = max((m[1] for m in rows if len(m) == 6), default=data["updated"])
    lines = [json.dumps(m, separators=(",", ":")) for m in rows]
    teams = [json.dumps(t) for t in data["teams"]]
    DATA.write_text('{"season":%s,"updated":%s,\n"teams":[\n%s],\n"matches":[\n%s]}\n' % (
        json.dumps(data["season"]), json.dumps(data["updated"]), ",\n".join(teams), ",\n".join(lines)))
    print(f"Saved {len(after)} results, {len(after - before)} of them new.")


if __name__ == "__main__":
    main()
