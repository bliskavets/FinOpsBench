import argparse
import sqlite3
from pathlib import Path

# ---------------------------------------------------------------------------
# We import the **public** helpers from the augmented tool-layer.  
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    get_company_first_year,
    get_company_metric_value,
    calculate_percentage_return,
    _get_connection,  # used only to reset the cached connection after (re)building the DB
)

# NOTE: `synthetic_db_generator_augmented.py` already contains *idempotent* helper
# functions (`create_schema`, `populate_data`) that we can call programmatically
# to (re)build the database when it is missing or appears to be empty.
try:
    # These imports will succeed because the generator script lives in the same
    # package/folder as this file.
    from synthetic_db_generator_augmented import create_schema, populate_data
except ImportError as exc:  # pragma: no cover – very unlikely in the eval env
    raise RuntimeError("Cannot import the DB-generator helpers; directory layout broken?") from exc


# ---------------------------------------------------------------------------
# 🩺  Defensive DB-initialisation helper
# ---------------------------------------------------------------------------

def ensure_database_is_ready(db_path: str = "synthetic_finance.db") -> None:
    """Make sure the SQLite file exists **and** contains the required tables/data.

    In the evaluation harness the DB *should* have been generated already, but
    occasionally that step is skipped (or the file is created in a different
    working directory).  We defensively (re)generate the DB whenever we detect
    that the key entity — "Apple Inc." — is not present in the *companies*
    master table.
    """

    needs_rebuild = False

    # (1) If the file does not exist at all → rebuild.
    if not Path(db_path).exists():
        needs_rebuild = True
    else:
        # (2) File exists.  Check whether expected company rows are present.
        try:
            if "Apple Inc." not in list_available_companies():
                needs_rebuild = True
        except sqlite3.Error:
            # Any SQL error (e.g. "no such table: companies") implies a corrupt
            # or partial DB.  Re-create from scratch.
            needs_rebuild = True

    if not needs_rebuild:
        return  # DB is fine → nothing to do

    # ------------------------------------------------------------------
    # (Re)build the SQLite database in-place using the generator helpers
    # ------------------------------------------------------------------
    # Delete corrupt/empty DB first so we start from a clean slate.
    Path(db_path).unlink(missing_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)
        populate_data(conn)
    finally:
        conn.close()

    # IMPORTANT: clear the cached connection inside *tools_augmented* so that
    # subsequent tool calls pick up the freshly-created DB.
    _get_connection.cache_clear()


# ---------------------------------------------------------------------------
# 🏁  Main logic – mirrors the intended reasoning path for an LLM agent
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script entry-point
    parser = argparse.ArgumentParser(
        description="Compute Apple’s cumulative total shareholder return for the four years ended 2014 (augmented edition)."
    )
    parser.add_argument("--output", required=True, help="Path where the answer will be written (plain text).")
    args = parser.parse_args()

    # 0️⃣  Defensive step – guarantee that the DB is present & populated.
    ensure_database_is_ready()

    # 1️⃣  Identify the canonical company name inside the DB.  In this synthetic
    #     dataset we know it is exactly "Apple Inc.", but we purposefully mimic
    #     an agent’s discovery step by doing a *substring* search.
    company_name = None
    for name in list_available_companies():
        if "apple" in name.lower():
            company_name = name
            break
    if company_name is None:
        raise RuntimeError("Failed to locate Apple in the database even after rebuild – logic error.")

    # 2️⃣  Determine the *base* year for which CUMULATIVE_VALUE is available.
    base_year = get_company_first_year(company_name)
    if base_year is None:
        raise RuntimeError("No cumulative-value data found for Apple – DB incomplete.")

    # 3️⃣  Fetch the cumulative values for *base_year* and the target year 2014.
    target_year = 2014
    start_val = get_company_metric_value(company_name, base_year)
    end_val   = get_company_metric_value(company_name, target_year)

    if start_val is None or end_val is None:
        raise RuntimeError("Missing metric values needed to calculate return.")

    # 4️⃣  Compute the percentage return (rounded to nearest whole number).
    answer = calculate_percentage_return(start_val, end_val)  # → "154%"

    # 5️⃣  Persist answer for the evaluation harness.
    Path(args.output).write_text(answer)


if __name__ == "__main__":
    main()
