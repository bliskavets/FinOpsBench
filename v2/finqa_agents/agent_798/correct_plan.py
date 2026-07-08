import argparse
from tools import get_total_obligation, get_obligation_amount_by_bucket

def compute_long_term_debt_balance_after_one_year() -> int:
    """
    Step-by-step logical plan:
    1. Ask the database (via Tool 1) what the current TOTAL outstanding long-term debt is.
    2. Ask the database (via Tool 2) how much of that total is contractually
       scheduled to be repaid within the next 12 months (bucket: less_than_1_year).
    3. Subtract the scheduled one-year payment from the current total to obtain
       the projected balance after one year – assuming the plan is executed and
       no additional debt is raised.
    """
    total_debt = get_total_obligation("long-term debt")
    payment_within_1_year = get_obligation_amount_by_bucket("long-term debt", "less_than_1_year")
    return total_debt - payment_within_1_year


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    balance_after_one_year = compute_long_term_debt_balance_after_one_year()
    with open(args.output, "w") as f:
        f.write(str(balance_after_one_year))


if __name__ == "__main__":
    main()