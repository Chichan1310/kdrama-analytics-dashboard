"""
build_database.py
-----------------
Builds the SQLite database from the generated CSV using sql/schema.sql,
then prints a quick sanity check. Standard library only (sqlite3, csv).

Run AFTER generate_dataset.py.
Output: data/kdrama.db
"""

import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CSV_PATH = os.path.join(ROOT, "data", "kdramas.csv")
DB_PATH = os.path.join(ROOT, "data", "kdrama.db")
SCHEMA_PATH = os.path.join(ROOT, "sql", "schema.sql")

NUMERIC_INT = {"drama_id", "release_year", "episodes", "awards_won", "user_reviews"}
NUMERIC_FLOAT = {"rating", "viewers_millions", "budget_musd", "revenue_musd"}


def coerce(col, val):
    if col in NUMERIC_INT:
        return int(val)
    if col in NUMERIC_FLOAT:
        return float(val)
    return val


def main():
    if not os.path.exists(CSV_PATH):
        raise SystemExit("CSV not found. Run scripts/generate_dataset.py first.")

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    with open(SCHEMA_PATH, encoding="utf-8") as f:
        cur.executescript(f.read())

    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        placeholders = ", ".join(["?"] * len(cols))
        insert_sql = f"INSERT INTO kdramas ({', '.join(cols)}) VALUES ({placeholders})"
        batch = []
        for row in reader:
            batch.append(tuple(coerce(c, row[c]) for c in cols))
        cur.executemany(insert_sql, batch)

    conn.commit()

    # --- sanity check ---
    n = cur.execute("SELECT COUNT(*) FROM kdramas").fetchone()[0]
    hits = cur.execute("SELECT COUNT(*) FROM hit_dramas").fetchone()[0]
    top = cur.execute(
        "SELECT title, rating FROM kdramas ORDER BY rating DESC, viewers_millions DESC LIMIT 3"
    ).fetchall()
    conn.close()

    print(f"[OK] Built {DB_PATH}")
    print(f"     Rows: {n:,} | Hits (rating>=8.5): {hits:,}")
    print("     Top rated:", ", ".join(f"{t} ({r})" for t, r in top))


if __name__ == "__main__":
    main()
