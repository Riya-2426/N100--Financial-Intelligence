import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "db" / "nifty100.db"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"

def create_database():
    conn = sqlite3.connect(DB_PATH)

    conn.execute("PRAGMA foreign_keys = ON;")

    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = f.read()

    conn.executescript(schema)

    conn.commit()
    conn.close()

    print("=" * 50)
    print("Database created successfully!")
    print(f"Database Path : {DB_PATH}")
    print("=" * 50)

if __name__ == "__main__":
    create_database()