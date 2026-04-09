"""Helper to initialize the ecommerce SQLite database from the seed SQL script."""
from __future__ import annotations
import sqlite3
from pathlib import Path

# __file__ is src/langchain_bot/db_init.py
BASE_DIR = Path(__file__).resolve().parents[2]  # project root
DB_PATH = BASE_DIR / "ecommerce.db"
SQL_SEED_PATH = BASE_DIR / "ecommerce_setup.sql"

def run_sql_script(db_path: Path, sql_path: Path) -> None:
    sql_text = sql_path.read_text(encoding="utf-8")
    with sqlite3.connect(db_path) as conn:
        conn.executescript(sql_text)
        conn.commit()

def init_database() -> Path:
    db_path = DB_PATH
    sql_path = SQL_SEED_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    run_sql_script(db_path, sql_path)
    return db_path

def main() -> None:
    db_path = init_database()
    print(f"Database created at: {db_path}")

if __name__ == "__main__":
    main()