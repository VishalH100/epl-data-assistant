import sqlite3
import pandas as pd

con = sqlite3.connect("data/epl.db")

print(pd.read_sql("PRAGMA table_info(matches)", con)["name"].tolist())
print(pd.read_sql("SELECT COUNT(*) AS total_rows FROM matches", con))
print(pd.read_sql("SELECT COUNT(*) AS empty_rows FROM matches WHERE HomeTeam IS NULL", con))
print(pd.read_sql(
    "SELECT HomeTeam, COUNT(*) AS home_wins FROM matches "
    "WHERE FTR = 'H' GROUP BY HomeTeam ORDER BY home_wins DESC LIMIT 5", con))