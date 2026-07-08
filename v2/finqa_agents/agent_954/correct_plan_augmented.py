import argparse
from pathlib import Path

from tools_augmented import (
    get_cumulative_value,
    compute_growth_factor,
    compute_profit,
    round_to_nearest_thousand,
)

# -----------------------------------------------------------------------------
# Constants describing the investment scenario (derived from the question text)
# -----------------------------------------------------------------------------
COMPANY_NAME = "Cadence Design Systems, Inc."
START_DATE = "1/3/2009"   # investment date
END_DATE = "1/2/2010"     # liquidation date
INITIAL_INVESTMENT = 1_000_000  # $1,000,000


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute total return for the Cadence Design Systems investment using augmented tools."
    )
    parser.add_argument("--output", required=True, help="Path to the file that will store the answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Obtain cumulative-return numbers through the higher-level helper.
    # ---------------------------------------------------------------------
    start_cum = get_cumulative_value(COMPANY_NAME, START_DATE)
    end_cum = get_cumulative_value(COMPANY_NAME, END_DATE)

    if start_cum is None or end_cum is None:
        raise ValueError("Missing cumulative return data; database may be corrupted.")

    # ---------------------------------------------------------------------
    # 2. Translate cumulative numbers into a growth factor (multiplicative).
    # ---------------------------------------------------------------------
    growth_factor = compute_growth_factor(start_cum, end_cum)

    # ---------------------------------------------------------------------
    # 3. Apply the growth factor to the initial investment to get profit.
    # ---------------------------------------------------------------------
    raw_profit = compute_profit(INITIAL_INVESTMENT, growth_factor)

    # ---------------------------------------------------------------------
    # 4. Round the profit to the nearest thousand (per scenario convention).
    # ---------------------------------------------------------------------
    rounded_profit = round_to_nearest_thousand(raw_profit)

    # ---------------------------------------------------------------------
    # 5. Persist result for the evaluation harness. Use integer string.
    # ---------------------------------------------------------------------
    Path(args.output).write_text(str(int(rounded_profit)), encoding="utf-8")


if __name__ == "__main__":
    main()
