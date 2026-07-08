import argparse
from tools import (
    get_expected_volatility,
    compute_percentage_change,
    floor_to_one_decimal,
)


def main():
    """Derive the percentual increase in expected volatility from 2007 to 2008
    using the abstractions provided in tools.py.
    """
    parser = argparse.ArgumentParser(description="Compute percentual increase in expected volatility (2007→2008).")
    parser.add_argument("--output", required=True, help="Destination file for the final answer")
    args = parser.parse_args()

    # 1) Fetch the two relevant volatility inputs via the database-backed tool.
    vol_2008 = get_expected_volatility(2008)  # e.g. 0.3845
    vol_2007 = get_expected_volatility(2007)  # e.g. 0.3677

    # 2) Calculate the percentage change.
    pct_change = compute_percentage_change(vol_2008, vol_2007)

    # 3) Format according to the business rule (floor to one decimal place + percent sign).
    answer = floor_to_one_decimal(pct_change)

    # 4) Persist the answer so the evaluation harness can read it later.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
