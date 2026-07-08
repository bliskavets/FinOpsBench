import argparse

from tools import get_cost_basis, get_fair_value


def compute_unrealized_gain_pre_tax(equity_fragment: str) -> str:
    """Compute the unrealized *pre-tax* gain for a given equity name fragment.

    The gain (in millions) is calculated as Fair Value – Cost Basis.
    The result is rounded to the nearest integer and returned as a string
    without decimals so that it can be compared directly with the expected
    answer format (e.g., "12").
    """
    cost = get_cost_basis(equity_fragment)
    fair = get_fair_value(equity_fragment)

    gain = fair - cost  # pre-tax unrealized gain in millions

    # Format as integer-like string (e.g., 12.0 -> "12")
    return str(int(round(gain)))


def main():
    parser = argparse.ArgumentParser(
        description="Correct plan that uses tools to compute the answer.")
    parser.add_argument("--output", required=True, help="Path where answer will be written.")
    args = parser.parse_args()

    answer = compute_unrealized_gain_pre_tax("bolsa mexicana de valores")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
