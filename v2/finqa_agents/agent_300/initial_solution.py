import argparse


def calculate_portion_due_next_12_months():
    """
    Based on the scenario, the company provided a maturity schedule (in thousands)
    of its aggregate long-term debt and capital lease obligations as of
    December 31, 2010.  The schedule lists the cash obligations due in each of the
    next five years and thereafter, along with a line for the total cash
    obligations.  To find the portion that is due within the next 12 months we
    need the amount due in the year 2011 and divide it by the total cash
    obligations.

    Table (figures already extracted from the note, in thousands):
        2011                              74,896
        2012                             625,884
        2013                                 618
        2014                           1,750,479
        2015                             600,489
        thereafter                      2,541,858
        total cash obligations          5,594,224

    Portion = 74,896 / 5,594,224  →  about 0.01339 → 1.3%
    """

    # Values taken from the maturity schedule (already thousands)
    amount_due_2011 = 74896        # within the next 12 months (year 2011)
    total_cash_obligations = 5594224

    portion = amount_due_2011 / total_cash_obligations * 100  # percentage

    # Round to one decimal place to match the presentation in the filing
    return f"{round(portion, 1)}%"


def main():
    parser = argparse.ArgumentParser(description="Compute the requested ratio and write it to a file")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written")
    args = parser.parse_args()

    answer = calculate_portion_due_next_12_months()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()