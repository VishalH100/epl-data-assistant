import glob
import sqlite3
import pandas as pd

# 1. Find all the CSV files
files = glob.glob("data/raw/*.csv")
print("Found", len(files), "files")

# 2. Read each one and stack them into one table
tables = []
for f in files:
    tables.append(pd.read_csv(f, encoding="latin-1"))
df = pd.concat(tables, ignore_index=True)

# 3. Save it into a database file
con = sqlite3.connect("data/epl.db")
df.to_sql("matches", con, if_exists="replace", index=False)
con.close()

print("Saved", len(df), "rows into data/epl.db")