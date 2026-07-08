import argparse
from tools import get_quarter_dividend_amount, compute_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1 – Gather the required raw facts through dedicated tools.
    # ------------------------------------------------------------------
    first_qtr_dividend = get_quarter_dividend_amount(year=2014, quarter=1)
    fourth_qtr_dividend = get_quarter_dividend_amount(year=2014, quarter=4)

    # ------------------------------------------------------------------
    # Step 2 – Derive the requested figure from those raw facts.
    # ------------------------------------------------------------------
    answer = compute_percentage(numerator=fourth_qtr_dividend, denominator=first_qtr_dividend)

    # ------------------------------------------------------------------
    # Step 3 – Persist the answer so that the evaluation scripts can pick it up.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()