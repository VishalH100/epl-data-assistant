import sqlite3
import pandas as pd

con = sqlite3.connect("data/epl.db")
print(pd.read_sql("SELECT * FROM matches LIMIT 5", con))