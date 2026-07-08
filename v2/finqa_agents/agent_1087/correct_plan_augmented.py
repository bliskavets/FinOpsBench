import argparse
import os
import sqlite3
from tools_augmented import (
    convert_readable_date_to_iso,
    resolve_ticker_to_instrument_id,
    get_calendar_date_id,
    get_closing_price,
    get_holders_of_record,
    compute_market_cap,
)

# We import the DB generator so that we can (re-)build the augmented DB on-the-fly
# if the current SQLite file is missing OR does not yet contain the augmented
# schema (e.g., when only the *initial* DB version exists).
try:
    import synthetic_db_generator_augmented as dbgen  # type: ignore
except ImportError:
    dbgen = None  # should never happen inside the official evaluation runtime


DB_PATH = os.getenv("SYNTH_FIN_DB_PATH", "synthetic_finance.db")


def _db_needs_rebuild() -> bool:
    """Return *True* when the on-disk DB is missing OR lacks the augmented schema."""
    if not os.path.exists(DB_PATH):
        return True

    # Quick sanity-check: make sure the critical tables exist. If they don't,
    # we assume the DB is the *initial* one created in step-2 and therefore has
    # to be replaced by the augmented version.
    try:
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='instruments';")
        exists = cur.fetchone() is not None
    finally:
        con.close()

    return not exists


def _ensure_augmented_db():
    """Create / overwrite the SQLite file so that the augmented schema is present."""
    if _db_needs_rebuild():
        if dbgen is None:
            raise RuntimeError("Augmented DB generator is unavailable – cannot rebuild DB.")
        # Build the DB in-place so that the subsequent tool calls can succeed.
        dbgen.main()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 0️⃣  Make sure we *do* have the augmented database in place
    # ------------------------------------------------------------------
    _ensure_augmented_db()

    # 1️⃣  Scenario-derived constants
    readable_date = "March 28, 2005"
    target_ticker = "CMKTX"  # common-stock ticker

    # 2️⃣  Hop-1  – human date → ISO
    iso_date = convert_readable_date_to_iso(readable_date)

    # 3️⃣  Hop-2  – ticker → instrument_id (after ensuring DB is correct)
    instrument_id = resolve_ticker_to_instrument_id(target_ticker)

    # 4️⃣  Hop-3  – ISO date → calendar date_id
    date_id = get_calendar_date_id(iso_date)

    # 5️⃣  Hop-4  – fetch atomic facts
    closing_price = get_closing_price(instrument_id, date_id)
    holders_count = get_holders_of_record(instrument_id, date_id)

    # 6️⃣  Hop-5  – compute answer
    market_cap = compute_market_cap(closing_price, holders_count)

    answer = f"$ {market_cap:.2f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
