import argparse, json, re, sys

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Scenario table (taken from the disclosure text). We embed exactly
    # the figures that appear in the filing.  The goal is to compute the
    # TOTAL cash outflow (in millions of dollars) for the stock
    # repurchases carried out during the last three months of 2018.
    # ------------------------------------------------------------------

    # Each entry: (total number of shares purchased, average price paid per share)
    # The question asks for the total *cash outflow*, therefore we must
    # include **all** shares purchased (not only the ones under the
    # publicly announced programme).  Multiplying the share count by the
    # average price for each period and then summing gives the cash that
    # actually left the company.  Finally, we convert the result to
    # millions and round to one decimal place because the answer given by
    # the company is presented that way (108.7).

    table_rows = [
        # September 30 2018 – November 3 2018
        (543_900, 42.64),
        # November 4 2018 – December 1 2018
        (650_048, 44.49),
        # December 2 2018 – December 29 2018
        (1_327_657, 42.61),
    ]

    total_cash = 0.0
    for shares, price in table_rows:
        total_cash += shares * price  # dollars

    total_cash_millions = total_cash / 1_000_000  # convert to millions

    # One-decimal rounding as in the company disclosure
    answer = f"{total_cash_millions:.1f}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()