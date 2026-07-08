import argparse
from tools import get_money_pool_balances, filter_payables, sum_amounts


def compute_payables_sum_2015_2017() -> int:
    """Follow the same multi-hop reasoning an agent is expected to perform:

    1. Pull the raw money-pool balances for the three years of interest.
    2. Keep only the lines that correspond to payables (negative amounts).
    3. Convert them to their absolute magnitudes so they can be added.
    4. Sum the three figures and return the total (still expressed in
       thousands, exactly as stored in the DB and requested in the
       question/answer pair).
    """
    # Hop 1 – obtain all balances for the inclusive window 2015-2017.
    balances = get_money_pool_balances(2015, 2017)

    # Hop 2 – isolate the payables and normalise the sign.
    payables_only = filter_payables(balances)

    # Hop 3 – aggregate.
    total = sum_amounts(payables_only)

    return total


def main():
    parser = argparse.ArgumentParser(description="Compute the required answer and save it to a file.")
    parser.add_argument("--output", required=True, help="Where to write the plain-text answer")
    args = parser.parse_args()

    answer = compute_payables_sum_2015_2017()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
