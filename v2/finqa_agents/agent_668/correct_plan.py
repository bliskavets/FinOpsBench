import argparse
from tools import get_federal_settlement_total, get_state_settlement_total


def compute_gross_adjustment_2009() -> int:
    """Compute the gross (federal + state) settlement adjustment for 2009
    and return it rounded to the nearest integer (millions)."""
    year = 2009
    federal_total = get_federal_settlement_total(year)
    state_total = get_state_settlement_total(year)

    gross_adjustment = federal_total + state_total
    # The question expects the answer expressed as an integer number of
    # millions, so we round to the nearest whole number.
    return round(gross_adjustment)


def main():
    parser = argparse.ArgumentParser(
        description="Determine the 2009 gross adjustment to unrecognized tax benefits (in millions)."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer_int = compute_gross_adjustment_2009()
    answer_str = str(answer_int)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
