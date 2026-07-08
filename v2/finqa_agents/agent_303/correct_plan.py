import argparse

from tools import fetch_collateral_amount, calculate_percent_change


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percent change in collateral held between 2008 and 2009 using predefined tools.")
    parser.add_argument("--output", required=True, help="File where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Retrieve collateral figures for the two years (in billions USD)
    collateral_2009 = fetch_collateral_amount(2009)
    collateral_2008 = fetch_collateral_amount(2008)

    # Step 2: Compute percentage change using the helper tool
    pct_change = calculate_percent_change(collateral_2009, collateral_2008)

    # Step 3: Format the answer exactly as required (one decimal place + percent sign)
    answer = f"{pct_change:.1f}%"

    # Persist the result so the evaluation pipeline can read it
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()