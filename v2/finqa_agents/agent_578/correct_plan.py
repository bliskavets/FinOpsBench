import argparse
from tools import get_principal_payment_due, calculate_change


def main():
    """Fetch the repayment amounts for 2006 and 2007 via the public tools
    and compute their difference (2006 – 2007).  The result is then written
    to the path supplied through the --output argument.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be stored")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: obtain the raw data (2 separate tool calls)
    # ------------------------------------------------------------------
    amount_2006 = get_principal_payment_due(2006)
    amount_2007 = get_principal_payment_due(2007)

    # ------------------------------------------------------------------
    # Step-2: perform the arithmetic using the dedicated helper tool
    # ------------------------------------------------------------------
    change = calculate_change(amount_2006, amount_2007)  # 2006 – 2007

    # Persist the answer so the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()