import argparse
from tools import get_exit_cost_liability_balance, compute_absolute_difference


def main():
    parser = argparse.ArgumentParser(description="Compute change in liability balance during 2014 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Pull the opening and closing balances for the 2014 period
    # ------------------------------------------------------------------
    opening_2014 = get_exit_cost_liability_balance("2014-01-01")
    closing_2014 = get_exit_cost_liability_balance("2014-12-31")

    # --------------------------------------------------------------
    # Step-2: Compute the absolute change during the year using the
    #         arithmetic helper tool provided in tools.py.
    # --------------------------------------------------------------
    change_2014 = compute_absolute_difference(opening_2014, closing_2014)

    # --------------------------------------------------------------
    # Step-3: Persist the answer so the evaluation harness can read it
    # --------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change_2014))


if __name__ == "__main__":
    main()
