import argparse
from pathlib import Path
import sys

# Import the granular tools from the augmented toolset
from tools_augmented import (
    find_security_id,
    get_reporting_period_id,
    get_quarter_metric,
    get_daily_close,
    compute_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the required growth-rate using the AUGMENTED tool suite."
    )
    parser.add_argument(
        "--output", required=True, help="Path to the file where the answer will be written"
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 ▸ Resolve the *security_id* for the company’s Class A shares
    # ------------------------------------------------------------------
    security_id = find_security_id(ticker="CLASSA")
    if security_id is None:
        sys.exit("Security with ticker 'CLASSA' not found in database.")

    # ------------------------------------------------------------------
    # STEP 2 ▸ Obtain the reporting-period identifier for 2007-Q4
    # ------------------------------------------------------------------
    period_id = get_reporting_period_id(security_id, year=2007, quarter="Q4")
    if period_id is None:
        sys.exit("Reporting period for 2007-Q4 not found.")

    # ------------------------------------------------------------------
    # STEP 3 ▸ Fetch the *high* price recorded in that quarter
    # ------------------------------------------------------------------
    high_price = get_quarter_metric(period_id, metric="high")
    if high_price is None:
        sys.exit("Quarterly high price not available.")

    # ------------------------------------------------------------------
    # STEP 4 ▸ Fetch the closing price on 2008-02-29 for the same security
    # ------------------------------------------------------------------
    close_price = get_daily_close(security_id, "2008-02-29")
    if close_price is None:
        sys.exit("Daily close for 2008-02-29 not available.")

    # ------------------------------------------------------------------
    # STEP 5 ▸ Compute the percentage change (growth-rate)
    # ------------------------------------------------------------------
    growth_rate = compute_percentage_change(start_price=high_price, end_price=close_price, dec_places=1)

    # ------------------------------------------------------------------
    # STEP 6 ▸ Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    Path(args.output).write_text(growth_rate)


if __name__ == "__main__":
    main()
