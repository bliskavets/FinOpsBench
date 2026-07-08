import argparse
from tools import list_cash_flow_categories, get_cash_flow_amount


def compute_net_change(year: int) -> int:
    """Compute net change in cash using the public tools.

    We purposefully avoid the convenience helper that already exists
    (calculate_net_change_in_cash) so that the plan demonstrates how an
    agent could arrive at the answer in multiple hops:
        1. Discover all cash-flow categories that matter.
        2. Individually query the amount for each category for the target year.
        3. Sum the retrieved values to obtain the net change.
    """
    categories = list_cash_flow_categories()
    total = 0
    for cat in categories:
        amount = get_cash_flow_amount(year, cat)
        total += amount
    return total


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer for the question using tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    answer_int = compute_net_change(2004)
    with open(args.output, "w") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()