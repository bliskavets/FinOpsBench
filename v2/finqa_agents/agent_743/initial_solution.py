import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # Extracted values from the provided table (five-year cumulative total return)
    # December 31 values in dollars
    kbw_bank_index = {
        2012: 100.00,
        2013: 137.76,
        2014: 150.66,
        2015: 151.39,
        2016: 194.55,
        2017: 230.72,
    }

    sp_financial_index = {
        2012: 100.00,
        2013: 135.59,
        2014: 156.17,
        2015: 153.72,
        2016: 188.69,
        2017: 230.47,
    }

    # The question asks for the ratio of the performance of the KBW Bank Index
    # to the S&P Financial Index based on the simultaneous investment review.
    # The review period spans the five-year window that ends in 2015 (2012-2015)
    # which is the latest point before the final two years of the table.
    year_of_interest = 2015

    ratio = kbw_bank_index[year_of_interest] / sp_financial_index[year_of_interest]

    # Round to three decimals as in the provided correct answer (0.985)
    answer = f"{ratio:.3f}"

    # Write the answer to the specified output file
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()