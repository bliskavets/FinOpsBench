import argparse
from pathlib import Path

from tools import fetch_cumulative_value, investment_profit


CADENCE_ENTITY = "Cadence Design Systems, Inc."
START_DATE = "1/3/2009"
END_DATE = "1/2/2010"
INITIAL_INVESTMENT = 1_000_000  # $1,000,000


def main():
    parser = argparse.ArgumentParser(description="Compute total return for Cadence Design Systems investment")
    parser.add_argument("--output", required=True, help="Path to output file where answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Fetch cumulative values from the database using the tools
    # ------------------------------------------------------------------
    start_cum_val = fetch_cumulative_value(CADENCE_ENTITY, START_DATE)
    end_cum_val = fetch_cumulative_value(CADENCE_ENTITY, END_DATE)

    if start_cum_val is None or end_cum_val is None:
        raise ValueError("Missing cumulative return data for Cadence Design Systems, Inc. in the database.")

    # ------------------------------------------------------------------
    # Step 2: Compute raw profit using the provided helper tool
    # ------------------------------------------------------------------
    raw_profit = investment_profit(INITIAL_INVESTMENT, start_cum_val, end_cum_val)

    # ------------------------------------------------------------------
    # Step 3: Round to the nearest thousand dollars, as in the scenario
    # ------------------------------------------------------------------
    rounded_profit = round(raw_profit / 1000) * 1000

    # ------------------------------------------------------------------
    # Step 4: Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(str(int(rounded_profit)), encoding="utf-8")


if __name__ == "__main__":
    main()
