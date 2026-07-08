import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# 1️⃣  Our domain-specific helper functions (tools) ---------------------------
# ---------------------------------------------------------------------------
# These are the abstractions that an agent would normally chain together.
# We keep the imports exactly as before – no change in their public contract.
from tools import (
    list_available_years,
    get_net_revenue,
    compute_percentage_change,
    DB_PATH,  # <-- path to the SQLite DB used by the helpers
)

# ---------------------------------------------------------------------------
# 2️⃣  Database bootstrap (🐛 bug-fix) ----------------------------------------
# ---------------------------------------------------------------------------
# Previous runs were failing with:
#     sqlite3.OperationalError: no such table: net_revenue
# That happens whenever the SQLite file exists *but* the schema / data have
# not been initialised (for instance, the first time the plan is executed).
#
# To make the plan **idempotent**, we create / re-create the DB *before* any
# query is executed.  We simply reuse the generator from step-2.
# ---------------------------------------------------------------------------
try:
    # Import *only at runtime* to avoid circular deps during type-checking.
    import synthetic_db_generator  # noqa: WPS433 (allow import inside function)

    # Always (re)build the DB so we are certain the required table exists.
    synthetic_db_generator.build_db(Path(DB_PATH))
except Exception as exc:  # pragma: no cover – defensive; should never fail
    raise RuntimeError("Failed to bootstrap the synthetic database") from exc

# ---------------------------------------------------------------------------
# 3️⃣  Deterministic solution -------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    TARGET_YEAR = 2008  # As asked in the question

    # 1. Discover which years we have in the database
    available_years = sorted(list_available_years())

    if TARGET_YEAR not in available_years:
        raise ValueError(f"Net-revenue figure for {TARGET_YEAR} not found in database.")

    # 2. Choose the most recent year before TARGET_YEAR that is in the DB
    previous_years = [y for y in available_years if y < TARGET_YEAR]
    if not previous_years:
        raise ValueError(f"No baseline year prior to {TARGET_YEAR} available to compute growth rate.")
    baseline_year = max(previous_years)

    # 3. Retrieve numeric values
    revenue_base = get_net_revenue(baseline_year)
    revenue_target = get_net_revenue(TARGET_YEAR)

    # 4. Compute % change to one decimal place (question expects one decimal)
    growth_rate = compute_percentage_change(revenue_base, revenue_target, decimals=1)

    # 5. Persist answer
    Path(args.output).write_text(growth_rate, encoding="utf-8")


if __name__ == "__main__":
    main()
