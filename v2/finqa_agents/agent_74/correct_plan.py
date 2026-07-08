import argparse

from tools import fetch_money_pool_amount, compute_percent_change


def main(output_path: str):
    """Compute the percent change in money-pool receivables/payables from 2001 to 2002
    using the abstraction tools and write the formatted answer to *output_path*."""

    # Step 1: obtain the signed amounts (in thousands of dollars) for both years
    amount_2001 = fetch_money_pool_amount(2001)
    amount_2002 = fetch_money_pool_amount(2002)

    # Step 2: compute percentage change using the shared helper
    pct_change = compute_percent_change(amount_2001, amount_2002)

    # Step 3: round to nearest whole percent and format with "%" sign
    answer = f"{round(pct_change)}%"

    # Persist the answer
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file that will contain the answer")
    args = parser.parse_args()
    main(args.output)
