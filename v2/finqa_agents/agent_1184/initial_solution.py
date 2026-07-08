import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file")
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    # "Unvested at December 31 2009" --> 1,441,499 awards
    # Weighted-average grant-date fair value for those unvested awards --> $44.89
    unvested_awards_2009 = 1_441_499
    weighted_avg_grant_date_fair_value = 44.89  # dollars per award

    # The value of the unvested restricted stock awards on 12/31/2009
    total_value = unvested_awards_2009 * weighted_avg_grant_date_fair_value

    answer = f"$ {total_value:,.2f} \n"  # match the required formatting

    # write result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()