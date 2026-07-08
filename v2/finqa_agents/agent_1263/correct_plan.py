import argparse
from tools import fetch_year_end_balance, compute_difference, list_available_fiscal_years


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # Optional: discover available years (demonstrates exploration via tool)
    years = list_available_fiscal_years()
    if 2006 not in years or 2007 not in years:
        raise ValueError("Required fiscal years not present in the database")

    # Retrieve the starting and ending balances using the provided tools.
    balance_2006 = fetch_year_end_balance(2006)
    balance_2007 = fetch_year_end_balance(2007)

    # Compute the net change between the two balances.
    net_change = compute_difference(balance_2006, balance_2007)

    # Format the answer: keep one decimal if needed, otherwise int-like string
    formatted = (
        str(round(net_change, 1)).rstrip("0").rstrip(".")
        if net_change % 1 == 0
        else str(round(net_change, 1))
    )

    with open(args.output, "w") as f:
        f.write(formatted)


if __name__ == "__main__":
    main()