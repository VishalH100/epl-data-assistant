import sqlite3
import pandas as pd

con = sqlite3.connect("data/epl.db")

print(pd.read_sql("PRAGMA table_info(matches)", con)["name"].tolist())
print(pd.read_sql("SELECT COUNT(*) AS total_rows FROM matches", con))
print(pd.read_sql("SELECT COUNT(*) AS empty_rows FROM matches WHERE Home_Team IS NULL", con))
print(pd.read_sql(
        """
    SELECT Home_Team, Away_Team, (Home_Goals + Away_Goals) AS total_goals
    FROM matches
    WHERE (Home_Goals + Away_Goals) = (
        SELECT MAX(Home_Goals + Away_Goals) FROM matches
    )
    ORDER BY total_goals DESC
    """, con))