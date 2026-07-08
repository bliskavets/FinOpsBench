import argparse
import os
import sqlite3
from typing import Optional

# We first IMPORT the *module* so we can monkey-patch its DB_PATH variable if
# we later discover that the SQLite file lives somewhere other than the default
# location.  The individual helper functions refer to ``tools.DB_PATH`` *at
# call-time*, so updating that global after the import is perfectly safe.
import tools  # noqa: E402  (imported early on purpose)
from tools import (
    list_obligation_categories,
    get_total_for_category,
    get_fiscal_2019_for_category,
)

# We will need the DB generator if the SQLite file is missing.
import synthetic_db_generator  # noqa: E402 – imported after tools intentionally

###############################################################################
# Helper utilities                                                            #
###############################################################################

TARGET_KEYWORDS = [
    "long-term debt",
    "current portion",
    "excluding capital lease obligations",
]

def _table_exists(db_path: str, table_name: str = "obligations") -> bool:
    """Return *True* if *table_name* exists in the SQLite file at *db_path*."""
    if not os.path.exists(db_path):
        return False
    try:
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,)
        )
        exists = cur.fetchone() is not None
    finally:
        conn.close()
    return exists


def _discover_db_path() -> str:
    """Locate the SQLite DB file that contains the *obligations* table.

    Search strategy (in order):
      1. Environment variable ``SYNTHETIC_DB_PATH`` if it points to a usable DB.
      2. The conventional filename ``synthetic_finance.db`` in the CWD.
      3. Any ``*.db`` file in the CWD that contains the expected table.
      4. As a last resort, (re)generate the canonical DB at
         ``synthetic_finance.db`` and return that path.
    """
    # 1️⃣  Respect explicit hint via env-var.
    env_path = os.environ.get("SYNTHETIC_DB_PATH")
    if env_path and _table_exists(env_path):
        return env_path

    # 2️⃣  Default path in the spec.
    default_path = "synthetic_finance.db"
    if _table_exists(default_path):
        return default_path

    # 3️⃣  Scan any *.db* file in the working directory.
    for fname in os.listdir():
        if fname.endswith(".db") and _table_exists(fname):
            return fname

    # 4️⃣  Nothing worked – generate afresh.
    synthetic_db_generator.create_db(default_path)
    return default_path


def _ensure_db_hooked_up() -> None:
    """Make sure tools.DB_PATH points to an SQLite file with the right table."""
    db_path = _discover_db_path()
    tools.DB_PATH = db_path  # Monkey-patch for *all* subsequently-invoked tools

###############################################################################
# Core logic                                                                  #
###############################################################################

def find_target_category() -> str:
    """Return the exact category string from the DB that matches our target."""
    for cat in list_obligation_categories():
        lowered = cat.lower()
        if all(kw in lowered for kw in TARGET_KEYWORDS):
            return cat
    raise ValueError("Could not locate the long-term-debt category in DB.")


def derive_answer() -> str:
    """Compute and return the requested percentage as a formatted string."""
    _ensure_db_hooked_up()

    category = find_target_category()
    total_amount = get_total_for_category(category)
    fiscal_2019_amount = get_fiscal_2019_for_category(category)

    percentage = (fiscal_2019_amount / total_amount) * 100
    return f"{percentage:.2f}%"

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():  # noqa: D401
    parser = argparse.ArgumentParser(description="Compute the requested percentage.")
    parser.add_argument("--output", required=True, help="File where the answer is written")
    args = parser.parse_args()

    answer = derive_answer()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":  # pragma: no cover
    main()
