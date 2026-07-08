import argparse
from tools import (
    fetch_total_net_interest_income_managed,
    fetch_cib_markets_net_interest_income,
)


def calculate_percentage(part: float, whole: float) -> float:
    """Helper to calculate percentage value (0-100) for part / whole."""
    if whole == 0:
        raise ValueError("Whole value is zero; cannot calculate percentage.")
    return (part / whole) * 100.0


def main():
    parser = argparse.ArgumentParser(
        description="Compute the 2016 share of CIB Markets net interest income in JPMorgan's total managed NII."
    )
    parser.add_argument("--output", required=True, help="Path to write the final answer string.")
    args = parser.parse_args()

    # Step 1: Retrieve needed values via the provided tools (1st hop per value)
    total_nii_2016 = fetch_total_net_interest_income_managed(2016)
    cib_nii_2016 = fetch_cib_markets_net_interest_income(2016)

    # Step 2: Combine the two numbers to obtain the requested percentage (2nd hop logic)
    pct = calculate_percentage(cib_nii_2016, total_nii_2016)

    # Step 3: Format according to the sample answer (one decimal + percent sign)
    answer = f"{pct:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
