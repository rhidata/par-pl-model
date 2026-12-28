# Par PL Model

The Premier League table measured against par, a 90-point season assumed to win the title: win every home match, win the seven easiest away matches (the three promoted teams and last season's 14th to 17th) and draw the other 12.

- `site/` is the web page. `site/data.json` holds the fixtures, results and last season's positions.
- `update.py` fetches results from football-data.org. It needs a free API key in `FOOTBALL_DATA_KEY`.
- `.github/workflows/update.yml` updates and publishes the site after each round and on Sundays at 8pm UK time. The key is stored as the repository secret `FOOTBALL_DATA_KEY`.

For a new season, change the season in `update.py`, the clubs there, and the season, teams and matches in `site/data.json`.

Football data provided by the Football-Data.org API. This project is not connected with the Premier League.
