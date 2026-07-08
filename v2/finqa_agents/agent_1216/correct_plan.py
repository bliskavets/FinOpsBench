import argparse

# Import the abstractions (tools) that sit on top of the SQLite DB
from tools import (
    get_opening_unrecognized_tax_benefit_balance,
    get_closing_unrecognized_tax_benefit_balance,
    calculate_percentage_change,
)

def main(output_path: str, fiscal_year: int = 2007) -> None:
    """Derive the percentage change in the balance of unrecognized tax benefits
    during *fiscal_year* by leveraging the high-level tools.

    Parameters
    ----------
    output_path : str
        Destination file where the final answer will be stored.
    fiscal_year : int, optional
        The year for which the metric is calculated. Default is 2007 (per task).
    """

    # Step 1 – retrieve opening & closing balances via dedicated tools
    opening_balance = get_opening_unrecognized_tax_benefit_balance(fiscal_year)
    closing_balance = get_closing_unrecognized_tax_benefit_balance(fiscal_year)

    # Step 2 – compute the % change using the shared utility
    pct_change = calculate_percentage_change(opening_balance, closing_balance)

    # Step 3 – format per requirements (single decimal place followed by "%")
    answer = f"{pct_change:.1f}%"

    # Persist answer
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(answer)


def cli():
    parser = argparse.ArgumentParser(description="Compute % change in unrecognized tax benefits for 2007.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()
    main(args.output)


if __name__ == "__main__":
    cli()
