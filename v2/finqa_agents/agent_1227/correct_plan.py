import argparse

from tools import (
    get_unrecognized_tax_benefit_ending_balance,
    get_amount_affecting_effective_tax_rate,
    compute_percentage,
)


def solve(year: int = 2017) -> str:
    """Return the required percentage for the given *year* as a string.

    The task asks: "what percentage of the ending balance in unrecognized tax
    benefits relates to unrecognized tax benefits that would have affected the
    effective tax rate as of december 31 , 2017?"

    Algebraically:  (amount_affecting_rate / ending_balance) * 100
    """
    ending_balance = get_unrecognized_tax_benefit_ending_balance(year)
    affecting_amount = get_amount_affecting_effective_tax_rate(year)

    percentage = compute_percentage(affecting_amount, ending_balance, decimals=1)

    # Ensure the output format mirrors expected answer – no superfluous zeros
    return f"{percentage:.1f}".rstrip("0").rstrip(".")


def main(output_path: str):
    answer = solve()
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required percentage and write it to a file.")
    parser.add_argument("--output", required=True, help="Path of the file to write the answer string to.")
    args = parser.parse_args()
    main(args.output)
