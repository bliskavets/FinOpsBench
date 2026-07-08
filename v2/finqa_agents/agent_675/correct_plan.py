import argparse
from datetime import date

# Import the public tools that were exposed in tools.py
from tools import (
    get_latest_dividend_id_before,
    get_dividend_per_share,
    get_holder_count_on_date,
)

# ---------------------------------------------------------------------------
# Domain-specific constants used in the deterministic "expert" plan
# ---------------------------------------------------------------------------

# 1. The valuation date that appears in the question wording
VALUATION_DATE = "2012-02-12"  # yyyy-mm-dd – the date contained in the question

# 2. The reference date on which the company actually disclosed its holder count
#    (taken from the scenario text – the closest available disclosure to our
#    valuation date).
HOLDER_COUNT_DISCLOSURE_DATE = "2012-02-16"


# ---------------------------------------------------------------------------
# Helper functions (pure Python – *not* external tools)
# ---------------------------------------------------------------------------

def compute_total_cash_dividend() -> float:
    """Compute the total cash dividend (in USD) that would be paid to all
    recorded holders based on the most recently announced dividend **before**
    the valuation date.
    """

    # --- Step 1: identify the relevant dividend record ---------------------------------
    div_id = get_latest_dividend_id_before(VALUATION_DATE)
    if div_id is None:
        raise RuntimeError(
            "No dividend announcement found prior to the valuation date – cannot continue."
        )

    # --- Step 2: obtain the per-share cash amount for that dividend ---------------------
    per_share_amt = get_dividend_per_share(div_id)

    # --- Step 3: fetch the number of holders of record around that time -----------------
    holder_cnt = get_holder_count_on_date(HOLDER_COUNT_DISCLOSURE_DATE)

    # --- Step 4: compute the aggregate cash outlay --------------------------------------
    total = round(per_share_amt * holder_cnt, 2)
    return total


def format_as_usd(value: float) -> str:
    """Format a floating-point number using the $ X.XX convention required by the
    evaluation harness (space after $).
    """
    return f"$ {value:.2f}"


# ---------------------------------------------------------------------------
# Main CLI entry-point --------------------------------------------------------
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Deterministic solution script.")
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written"
    )
    args = parser.parse_args()

    total_dividend = compute_total_cash_dividend()
    answer_str = format_as_usd(total_dividend)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
