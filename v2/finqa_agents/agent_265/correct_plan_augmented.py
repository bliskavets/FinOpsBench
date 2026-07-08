import argparse

# ---------------------------------------------------------------------------
# Ensure the *augmented* database schema is present BEFORE importing the tools
# ---------------------------------------------------------------------------
# Rationale: When the simple DB generator has already been executed, a
#   `synthetic_finance.db` file with the *old* (simpler) schema may exist.
#   That schema lacks the foreign-key columns (`segment_id`, `date_id`, …)
#   expected by the augmented tools which results in run-time errors such as:
#       sqlite3.OperationalError: no such column: g.segment_id
#   To guarantee that the correct schema is available we (re-)build the
#   database here unconditionally – the augmented generator removes any
#   pre-existing file before creating the new schema, so this is safe and
#   idempotent.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database as _build_augmented_db

# This will DELETE any existing `synthetic_finance.db` and create the rich
# augmented schema with all lookup tables & data.
_build_augmented_db()

# Now it is safe to import the tool layer which assumes the augmented schema.
from tools_augmented import (
    get_year_end_date,
    get_goodwill_entry,
    convert_to_usd,
    list_segments,
)

# ---------------------------------------------------------------------------
# Business-logic constants
# ---------------------------------------------------------------------------
FISCAL_YEAR = 2014
PUBLIC_SEGMENT = "public"
TOTAL_SEGMENT = "consolidated"


def compute_public_percentage(fiscal_year: int) -> str:
    """Return the percentage (one decimal place + "%") that the *public*
    goodwill balance represents of the *consolidated* balance for *fiscal_year*.
    """
    # 1️⃣  Resolve fiscal-year-end date (e.g. "2014-12-31")
    year_end_date = get_year_end_date(fiscal_year)

    # 2️⃣  Sanity-check that the two required segments have data for that date.
    available_segments = list_segments(year_end_date)
    if PUBLIC_SEGMENT not in available_segments or TOTAL_SEGMENT not in available_segments:
        raise ValueError("Required segments missing for date " + year_end_date)

    # 3️⃣  Fetch goodwill entries (amount & currency)
    public_entry = get_goodwill_entry(PUBLIC_SEGMENT, year_end_date)
    total_entry = get_goodwill_entry(TOTAL_SEGMENT, year_end_date)

    # 4️⃣  Convert to USD (handles non-USD distractors; no-op for USD)
    public_usd = convert_to_usd(public_entry["amount_millions"], public_entry["currency"], year_end_date)
    total_usd = convert_to_usd(total_entry["amount_millions"],  total_entry["currency"],  year_end_date)

    if total_usd == 0:
        raise ZeroDivisionError("Consolidated goodwill balance is zero; cannot compute percentage")

    # 5️⃣  Compute ratio, round and format
    percentage = round((public_usd / total_usd) * 100, 1)
    return f"{percentage}%"


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer string")
    args = parser.parse_args()

    answer = compute_public_percentage(FISCAL_YEAR)

    with open(args.output, "w") as fh:
        fh.write(answer)

    # Also print to stdout for convenience when run manually
    print(answer)


if __name__ == "__main__":
    main()
