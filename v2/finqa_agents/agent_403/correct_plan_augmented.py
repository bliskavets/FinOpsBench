import argparse
import os

# Ensure the *augmented* database schema (with currencies table, etc.) exists **before**
# we try to query it through the tool layer.  Re-creating the DB is idempotent because the
# builder script uses INSERT OR REPLACE / OR IGNORE semantics.
try:
    from synthetic_db_generator_augmented import build_database  # type: ignore
except ImportError as exc:  # pragma: no cover – this should never happen in the eval env
    raise SystemExit("Unable to import the augmented DB generator: " + str(exc))

# ---------------------------------------------------------------------------
# Tool layer – strictly limited to what an *agent* would be able to call.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_benchmark_currencies,
    get_price_in_currency,
    convert_currency,
    compute_percentage_change,
)

DB_PATH = "synthetic_finance.db"  # must match the constant inside tools_augmented.py


def ensure_database():
    """Create / overwrite the augmented SQLite DB so all subsequent queries succeed."""
    # We (re)build the database unconditionally.  This keeps the test harness simple and
    # guarantees the augmented schema is present even if a previous step created an older,
    # simpler version of the file.
    build_database(DB_PATH)


def compute_wti_pct_increase_2009_to_2011() -> str:
    """Return the percent increase (formatted with a trailing "%") in WTI prices."""

    # 1️⃣  Make sure DB is ready.
    ensure_database()

    # 2️⃣  Discover which currencies WTI is stored in.  The augmented generator guarantees
    #     both USD **and** EUR rows exist.  We purposely choose EUR so that we must perform
    #     a currency-conversion hop, exercising more of the tool surface area.
    currencies = list_benchmark_currencies("WTI Crude Oil")
    preferred_curr = "EUR" if "EUR" in currencies else "USD"

    # 3️⃣  Fetch the 2009 and 2011 prices in the chosen currency.
    price_2009_foreign = get_price_in_currency("WTI Crude Oil", 2009, preferred_curr)
    price_2011_foreign = get_price_in_currency("WTI Crude Oil", 2011, preferred_curr)

    # 4️⃣  Convert both numbers to USD so that the percentage is expressed in the unit
    #     implicitly required by the question (dollars per barrel).
    price_2009_usd = convert_currency(price_2009_foreign, preferred_curr, "USD")
    price_2011_usd = convert_currency(price_2011_foreign, preferred_curr, "USD")

    # 5️⃣  Compute the percentage increase and format the answer with a single decimal.
    pct_increase = compute_percentage_change(price_2009_usd, price_2011_usd, decimals=1)
    return f"{pct_increase}%"


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the spec used by the evaluation harness.
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage increase in WTI crude oil price from 2009 to 2011 (augmented plan)"
    )
    parser.add_argument("--output", required=True, help="Path to the file that will contain the answer")
    args = parser.parse_args()

    answer_str = compute_wti_pct_increase_2009_to_2011()

    # Persist answer for downstream comparison.
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer_str)


if __name__ == "__main__":
    main()
