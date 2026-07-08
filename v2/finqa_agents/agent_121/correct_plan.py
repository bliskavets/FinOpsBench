import argparse, math
from datetime import datetime

from tools import (
    list_dividend_declarations,
    get_dividend_per_share,
    get_registered_holder_count,
)


COMPANY_NAME = "ExampleCo"
DECLARATION_YEAR = 2019


def choose_relevant_dividend(declarations):
    """For this simple scenario pick the first declaration in chronological order."""
    if not declarations:
        raise ValueError("No dividend declarations found for company in the given year.")
    # declarations are already ordered by declaration_date ASC in list_dividend_declarations
    return declarations[0]


def compute_potential_cash_payment(company_name: str, year: int) -> float:
    # 1. Identify dividend declaration(s) in the given year
    declarations = list_dividend_declarations(company_name, year)
    chosen = choose_relevant_dividend(declarations)
    dividend_id = chosen["id"]
    declaration_date = chosen["declaration_date"]  # ISO string

    # 2. Fetch dividend per-share amount
    per_share = get_dividend_per_share(dividend_id)
    if per_share is None:
        raise ValueError(f"Dividend id {dividend_id} does not exist in DB.")

    # 3. Obtain registered holder count on (or prior to) declaration date
    holders = get_registered_holder_count(company_name, declaration_date)
    if holders is None:
        raise ValueError("No shareholder snapshot available for the company.")

    # 4. Compute potential cash obligation
    return per_share * holders


def format_answer(value: float) -> str:
    """Return integer if the float is very close to an integer, else 2 decimal places."""
    if math.isclose(value, round(value)):
        return str(int(round(value)))
    return f"{value:.2f}"


def main():
    parser = argparse.ArgumentParser(description="Compute potential cash dividend payment using tools.")
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    result = compute_potential_cash_payment(COMPANY_NAME, DECLARATION_YEAR)
    answer_str = format_answer(result)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
