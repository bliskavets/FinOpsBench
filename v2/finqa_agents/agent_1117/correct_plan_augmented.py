import argparse
import re
from tools_augmented import (
    find_note_id_by_exact_name,
    get_coupon_rate_percent,
    get_principal_balance_million,
    compute_annual_interest_expense,
)

# -----------------------------------------------------------------------------
# Constants describing the target security & fiscal year
# -----------------------------------------------------------------------------
NOTE_NAME = "7.125% notes"
YEAR = 2005


# -----------------------------------------------------------------------------
# Helper – graceful fallback if the coupon-rate table lacks a record
# -----------------------------------------------------------------------------

def _extract_rate_from_note_name(note_name: str) -> float:
    """Parse a rate like ``'7.125% notes'`` → ``7.125``.

    This is only invoked when the dedicated DB tool cannot supply a rate
    (which can happen if the synthetic DB accidentally omitted the row).
    """
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)%", note_name)
    if not m:
        raise ValueError(f"Unable to parse rate from note name '{note_name}'.")
    return float(m.group(1))


# -----------------------------------------------------------------------------
# Main execution – fetch data via tools, handle corner-cases, compute answer
# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # 1️⃣  Resolve internal *note_id* first
    note_id = find_note_id_by_exact_name(NOTE_NAME)

    # 2️⃣  Get the principal balance (always present in augmented DB)
    principal_million = get_principal_balance_million(note_id, YEAR)

    # 3️⃣  Try to obtain the coupon rate from the DB; fall back to parsing the
    #     note name if the rate entry is missing (robustness against data skew).
    try:
        rate_percent = get_coupon_rate_percent(note_id, YEAR)
    except ValueError:
        rate_percent = _extract_rate_from_note_name(NOTE_NAME)

    # 4️⃣  Compute the annual interest expense (in millions of USD)
    interest_expense_million = compute_annual_interest_expense(principal_million, rate_percent)

    # 5️⃣  Persist answer for the evaluation harness
    with open(args.output, "w", encoding="utf-8") as fp:
        fp.write(str(interest_expense_million))


if __name__ == "__main__":
    main()
