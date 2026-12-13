import json
import sqlite3
import pandas as pd

con = sqlite3.connect("data/epl.db")
m = pd.read_sql("SELECT * FROM matches", con)

# One row per team per match (home and away stacked together)
home = pd.DataFrame({
    "Season": m.Season, "team": m.Home_Team, "opp": m.Away_Team, "venue": "home",
    "gf": m.Home_Goals, "ga": m.Away_Goals, "xgf": m.Home_xG, "xga": m.Away_xG})
away = pd.DataFrame({
    "Season": m.Season, "team": m.Away_Team, "opp": m.Home_Team, "venue": "away",
    "gf": m.Away_Goals, "ga": m.Home_Goals, "xgf": m.Away_xG, "xga": m.Home_xG})
t = pd.concat([home, away], ignore_index=True)
t["pts"] = (t.gf > t.ga) * 3 + (t.gf == t.ga) * 1
t["gd"] = t.gf - t.ga


def record(df):
    return int((df.gf > df.ga).sum()), int((df.gf == df.ga).sum()), int((df.gf < df.ga).sum())


season_rows = []
for (season, team), g in t.groupby(["Season", "team"]):
    w, d, l = record(g)
    season_rows.append({"Season": season, "team": team, "P": len(g), "W": w, "D": d, "L": l,
                        "GF": int(g.gf.sum()), "GA": int(g.ga.sum()), "pts": int(g.pts.sum())})
table = pd.DataFrame(season_rows)
table["GD"] = table.GF - table.GA
table = table.sort_values(["Season", "pts", "GD", "GF"], ascending=[True, False, False, False])
table["rank"] = table.groupby("Season").cumcount() + 1

docs = []
for _, r in table.iterrows():
    g = t[(t.Season == r.Season) & (t.team == r.team)]
    hw, hd, hl = record(g[g.venue == "home"])
    aw, ad, al = record(g[g.venue == "away"])
    best = g.loc[g.gd.idxmax()]
    worst = g.loc[g.gd.idxmin()]
    clean = int((g.ga == 0).sum())
    blank = int((g.gf == 0).sum())
    xgf, xga = g.xgf.sum(), g.xga.sum()
    diff = r.GF - xgf
    attack = "scored more goals than their chances suggested" if diff > 3 else (
        "scored fewer goals than their chances suggested" if diff < -3 else
        "scored roughly as many goals as their chances suggested")
    text = (
        f"{r.team} in the {r.Season} Premier League season. "
        f"{r.team} finished in position {r['rank']} with {r.pts} points from {r.P} matches "
        f"({r.W} wins, {r.D} draws, {r.L} losses). "
        f"They scored {r.GF} goals and conceded {r.GA}, a goal difference of {r.GD:+d}. "
        f"At home they won {hw}, drew {hd} and lost {hl}; away from home they won {aw}, drew {ad} and lost {al}. "
        f"Their biggest win was {best.gf}-{best.ga} against {best.opp} ({best.venue}), "
        f"and their heaviest defeat was {worst.gf}-{worst.ga} against {worst.opp} ({worst.venue}). "
        f"They kept {clean} clean sheets and failed to score in {blank} matches. "
        f"Their expected goals (xG) were {xgf:.1f} for and {xga:.1f} against, so they {attack}."
    )
    docs.append({"id": f"{r.Season}-{r.team}", "text": text,
                 "metadata": {"season": r.Season, "team": r.team, "type": "team_season"}})

# One short overview per season
for season, s in m.groupby("Season"):
    tab = table[table.Season == season]
    champ = tab.iloc[0]
    total = int((s.Home_Goals + s.Away_Goals).sum())
    top = s.assign(tot=s.Home_Goals + s.Away_Goals).sort_values("tot", ascending=False).iloc[0]
    scorer = tab.sort_values("GF", ascending=False).iloc[0]
    text = (
        f"Overview of the {season} Premier League season. "
        f"{champ.team} won the title with {champ.pts} points. "
        f"There were {len(s)} matches and {total} goals, an average of {total / len(s):.2f} goals per match. "
        f"{scorer.team} scored the most goals with {scorer.GF}. "
        f"One of the highest scoring matches was {top.Home_Team} {top.Home_Goals}-{top.Away_Goals} {top.Away_Team}."
    )
    docs.append({"id": f"{season}-overview", "text": text,
                 "metadata": {"season": season, "team": "all", "type": "season_overview"}})

with open("data/reports.json", "w", encoding="utf-8") as f:
    json.dump(docs, f, indent=1)
print(f"Wrote {len(docs)} reports to data/reports.json")
print("\nExample report:\n" + docs[0]["text"])