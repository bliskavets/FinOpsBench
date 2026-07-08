import argparse
import sqlite3
from pathlib import Path

# Ensure the augmented database exists **and** contains the metric rows we
# rely on.  We rebuild it every time to avoid any stale / partial state that
# might have been produced by previous steps in the test harness.
from synthetic_db_generator_augmented import build_schema as _build_augmented_db

# Augmented, semantic tool-layer (the same one the agent will use)
from tools_augmented import get_metric_value, get_share_count

###############################################################################
# Helpers                                                                     #
###############################################################################

def _ensure_fresh_augmented_db() -> None:
    """(Re)create the augmented SQLite DB at the standard location.

    The evaluation harness may have executed the *minimal* DB generator first,
    leaving us with a database that lacks the `metric_*` tables required by the
    augmented tool-set.  To guarantee that the correct tables *and* rows are
    present we simply rebuild the DB in-place via `build_schema` every time
    this script is executed.
    """
    db_path = Path(__file__).with_name("synthetic_finance.db")
    conn = sqlite3.connect(str(db_path))  # read-write connection
    try:
        _build_augmented_db(conn)         # idempotent: drops & recreates tables
    finally:
        conn.close()


###############################################################################
# Core computation                                                            #
###############################################################################

def compute_net_income_millions(year: int) -> float:
    """Return the *absolute* net income for *year* (millions, 1-dp)."""
    eps = get_metric_value("diluted_eps", year)           # may be negative
    shares_mil = get_share_count("common", year, "diluted")
    net_income = abs(eps) * shares_mil                     # both already millions-compatible
    return round(net_income, 1)


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Compute 2008 net income (millions).")
    parser.add_argument("--output", required=True, help="File to write the scalar answer to")
    args = parser.parse_args()

    # 1️⃣  Guarantee the augmented DB is present & fresh
    _ensure_fresh_augmented_db()

    # 2️⃣  Perform the calculation using the high-level tools
    answer_val = compute_net_income_millions(2008)

    # 3️⃣  Persist plain-text answer (no extra whitespace)
    Path(args.output).write_text(str(answer_val))


if __name__ == "__main__":
    main()