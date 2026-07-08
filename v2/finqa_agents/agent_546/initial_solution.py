import argparse


def compute_yearly_interest_expense():
    """Compute yearly interest expense associated with Certegy merger notes.

    From the scenario description we know:
        - Aggregate principal amount of unsecured fixed-rate notes: $200 million
        - Coupon (fixed-rate): 4.75 % per year
    The yearly interest expense (in millions) is therefore:
        200 * 4.75 / 100 = 9.5 (million)
    """
    principal_million = 200        # in millions of USD
    rate_percent = 4.75            # annual coupon rate
    interest_expense_million = principal_million * rate_percent / 100.0
    # We return value rounded to one decimal as shown in the reference answer
    return f"{interest_expense_million:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Compute yearly interest expense linked to Certegy merger notes.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    answer = compute_yearly_interest_expense()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
