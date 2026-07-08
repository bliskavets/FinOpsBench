import argparse
from pathlib import Path

# ---------------------------------------------------------------------------
# We **eagerly** (re-)build the augmented DB to guarantee that the rich schema
# and seed data required by the tools are present.  If the DB already exists
# the generator will wipe and recreate it so we always start from a clean,
# deterministic state.  This avoids situations where an earlier, simpler DB
# (missing the `companies` table, for instance) is still present on disk.
# ---------------------------------------------------------------------------

from synthetic_db_generator_augmented import build_database  # type: ignore

DB_FILE = "synthetic_finance.db"  # must stay in sync with tools_augmented.py

# Trigger a fresh build **before** importing the tools that rely on it.
# Doing it up-front makes the script idempotent and immune to CI ordering.
build_database(DB_FILE)

# ---------------------------------------------------------------------------
# Now that the database definitely exists and is fully populated we can import
# the high-level tool abstractions that query it.
# ---------------------------------------------------------------------------

from tools_augmented import (
    find_company_id_by_ticker,
    get_latest_dividend_id_before,
    get_dividend_per_share,
    get_latest_holder_count_before,
    multiply,
)

# ---------------------------------------------------------------------------
# Domain constants pulled from the scenario + question wording
# ---------------------------------------------------------------------------

TICKER = "CMKTX"        # company symbol mentioned in the narrative
VALUATION_DATE = "2012-02-12"  # the reference date from the question

# ---------------------------------------------------------------------------
# Core deterministic logic
# ---------------------------------------------------------------------------

def compute_total_dividend() -> float:
    """Follow the financial reasoning chain to arrive at the required dollar
    amount (rounded to two decimals).
    """

    # 1️⃣  Map public ticker ➜ internal company_id used by the DB.
    company_id = find_company_id_by_ticker(TICKER)
    if company_id is None:
        raise RuntimeError(f"Company with ticker {TICKER} not found in DB even after rebuild.")

    # 2️⃣  Locate *the* most recent dividend announcement **on/before** the
    #     valuation date.
    dividend_id = get_latest_dividend_id_before(company_id, VALUATION_DATE)
    if dividend_id is None:
        raise RuntimeError("No dividend announcement found on/before valuation date.")

    # 3️⃣  Grab the per-share cash amount for that dividend.
    per_share_amount = get_dividend_per_share(dividend_id)

    # 4️⃣  Fetch the latest disclosed holder count that is *not later* than the
    #     valuation date.
    holder_count = get_latest_holder_count_before(company_id, VALUATION_DATE)
    if holder_count is None:
        raise RuntimeError("No holder count disclosure available on/before valuation date.")

    # 5️⃣  Aggregate using the helper tool so rounding is consistent.
    total_cash = multiply(per_share_amount, holder_count)
    return total_cash


def format_usd(value: float) -> str:
    """Render a float as “$ X.XX” (note the space) exactly as required by the
    evaluation harness.
    """
    return f"$ {value:.2f}"

# ---------------------------------------------------------------------------
# CLI wrapper – used by the evaluation harness
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Deterministic solution using augmented DB + tools")
    parser.add_argument("--output", required=True, help="File where the answer string will be written")
    args = parser.parse_args()

    answer_value = compute_total_dividend()
    answer_str = format_usd(answer_value)

    Path(args.output).write_text(answer_str)


if __name__ == "__main__":
    main()
