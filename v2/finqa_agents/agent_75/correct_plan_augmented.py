import argparse
from datetime import datetime

from tools_augmented import (
    list_companies,
    fetch_company_id,
    get_latest_dividend_id,
    get_dividend_amount_by_id,
    calculate_total_dividend,
)

# ---------------------------------------------------------------------------
# Constants that define the benchmark scenario
# ---------------------------------------------------------------------------
TICKER = "ACM"            # The company whose shares we hold
SHARES_HELD = 1000         # Number of shares specified in the question
CUTOFF_DATE = "May 30 2014"  # The date on which the investor holds the shares


# ---------------------------------------------------------------------------
# Helper – tiny date-parser used only for sorting/comparison inside this file
# ---------------------------------------------------------------------------

def _parse_date(date_str: str) -> datetime:
    parts = date_str.strip().split()
    parts[0] = parts[0].capitalize()
    fixed = " ".join(parts)
    return datetime.strptime(fixed, "%B %d %Y")


# ---------------------------------------------------------------------------
# Core logic replicated as explicit, deterministic steps (no agents involved)
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Deterministic solution that uses tools_augmented to answer the benchmark question."
    )
    parser.add_argument("--output", required=True, help="File path to write the final answer")
    args = parser.parse_args()

    # 1. Discover the company id corresponding to the ticker we are interested in.
    company_id = fetch_company_id(TICKER)
    if company_id is None:
        raise RuntimeError(f"Could not find company id for ticker '{TICKER}'.")

    # (Optional / decorative) – demonstrate that multiple companies exist.
    #       This call is not strictly required but shows the environment’s richness.
    _ = list_companies()

    # 2. Identify the dividend **id** whose record date is the latest one that
    #    is still *on or before* the cutoff date.
    latest_dividend_id = get_latest_dividend_id(company_id, CUTOFF_DATE)
    if latest_dividend_id is None:
        total_cash = 0.0  # No eligible dividend
    else:
        # 3. Retrieve the amount per share for that dividend id.
        amount_per_share = get_dividend_amount_by_id(latest_dividend_id)
        if amount_per_share is None:
            raise RuntimeError(
                f"Dividend id {latest_dividend_id} unexpectedly missing in database."
            )

        # 4. Calculate the total cash received given the number of shares held.
        total_cash = calculate_total_dividend(amount_per_share, SHARES_HELD)

    # 5. Persist the answer as a plain string (matching grading expectations).
    with open(args.output, "w") as f:
        # If the value is an integer, drop the decimal part to match example.
        if float(total_cash).is_integer():
            f.write(str(int(total_cash)))
        else:
            f.write(str(total_cash))


if __name__ == "__main__":
    main()
