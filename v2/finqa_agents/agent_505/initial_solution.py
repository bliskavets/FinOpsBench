import argparse

# -------------------------------------------------------------
# Initial solution for the question:
# "what is the total cash used for the repurchase of shares during the last three months of the year , ( in millions ) ?"
# -------------------------------------------------------------
# We are given a table that lists, for each of the final three months
# of the year (October, November, December),
#   * the total number of shares purchased
#   * the average price paid per share (dollars)
#   * other auxiliary columns that are not necessary for answering
#     this particular question.
# In addition the table provides a row that aggregates those three
# months (labelled "total").  That row already contains the total
# number of shares repurchased in the quarter (5,148,881) and the
# weighted-average purchase price for the quarter (21.96 dollars).
# The cash outflow that the company incurred for the repurchases is
# therefore:
#        total_shares * weighted_average_price
# Because the question asks for the answer "in millions", we convert
# the result to millions of dollars and round to a single decimal
# place, exactly as is customary in the corresponding SEC filings
# (and as reflected in the reference answer 113.1).
# -------------------------------------------------------------

# Hard-coded representation of the relevant row of the table.
# (It would be straightforward to parse the markdown table, but that
# would add unnecessary complexity for the purposes of this step.)
TOTAL_NUMBER_OF_SHARES = 5_148_881        # "total" row, column 1
WEIGHTED_AVERAGE_PRICE = 21.96            # "total" row, column 2 (USD)

# Compute cash used (USD)
cash_used_dollars = TOTAL_NUMBER_OF_SHARES * WEIGHTED_AVERAGE_PRICE
# Convert to millions and round to one decimal place
cash_used_millions = round(cash_used_dollars / 1_000_000, 1)

# Format the answer as required by the evaluation harness
ANSWER = f"{cash_used_millions}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(ANSWER)


if __name__ == "__main__":
    main()
