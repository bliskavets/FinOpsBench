import argparse
from tools import get_valuation_allowance_decrease, get_year_end_balance


def compute_percentage(numerator: int, denominator: int) -> str:
    """Return a percentage string rounded to one decimal place (keeps sign)."""
    pct = numerator / denominator * 100.0
    return f"{round(pct, 1):.1f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # 1️⃣  Retrieve the two required numeric pieces via the exposed Tools.
    decrease_2014 = get_valuation_allowance_decrease(2014)
    balance_2014 = get_year_end_balance(2014)

    # 2️⃣  Compute the ratio (decrease ÷ balance) expressed as a percentage.
    answer = compute_percentage(decrease_2014, balance_2014)

    # 3️⃣  Persist the answer for downstream evaluation.
    with open(args.output, "w") as f:
        f.write(answer)

    # Helpful for manual runs.
    print(answer)


if __name__ == "__main__":
    main()