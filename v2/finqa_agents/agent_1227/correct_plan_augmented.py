import argparse

from tools_augmented import (
    get_fiscal_year_id,
    get_unrecognized_tax_benefit_balance,
    get_effective_tax_rate_impact,
    compute_percentage,
)


def solve(year: int = 2017) -> str:
    """Follow a multi-hop path through the augmented tool layer to compute
    the requested percentage for *year*.

    1. Translate the calendar year into an internal fiscal-year ID.
    2. Fetch the *ending* balance of unrecognised tax benefits.
    3. Retrieve the amount that would have affected the effective tax rate.
    4. Calculate the percentage (rounded to one decimal place).
    """
    fiscal_id = get_fiscal_year_id(year)

    ending_balance = get_unrecognized_tax_benefit_balance(
        fiscal_id, balance_type="ending"
    )
    affecting_amount = get_effective_tax_rate_impact(fiscal_id)

    percentage = compute_percentage(affecting_amount, ending_balance, decimals=1)

    # Convert to compact string representation (no trailing .0)
    return f"{percentage:.1f}".rstrip("0").rstrip(".")


def main(output_path: str):
    answer = solve()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the desired percentage using augmented tools and write it to a file."
    )
    parser.add_argument(
        "--output", required=True, help="Path of the file to write the answer string to."
    )
    args = parser.parse_args()
    main(args.output)
