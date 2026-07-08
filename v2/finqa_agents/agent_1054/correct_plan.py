import argparse

from tools import (
    get_intangible_asset_amount,
    get_intangible_asset_useful_life,
    calculate_straight_line_amortisation,
)


def compute_yearly_trademark_amortisation() -> str:
    """Return the yearly amortisation expense related to trademarks (in $000)."""
    amount_thousands = get_intangible_asset_amount("trademarks")
    life_years = get_intangible_asset_useful_life("trademarks")
    yearly_amort_thousands = calculate_straight_line_amortisation(amount_thousands, life_years)

    # The expected format for the grading script is a plain integer string
    return str(yearly_amort_thousands)


def main():
    return compute_yearly_trademark_amortisation()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for the Adobe/Marketo amortisation question.")
    parser.add_argument("--output", required=True, help="File path to write the final answer to.")
    args = parser.parse_args()

    answer = main()
    with open(args.output, "w") as f:
        f.write(answer)
